import datetime as dt
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('show_stocks',ROOT/'show_stocks.py')
stocks=importlib.util.module_from_spec(spec);spec.loader.exec_module(stocks)

def source():
    return {'itemCode':'005930','stockName':'테스트 주식','closePrice':'100,000','fluctuationsRatio':'1.25','marketStatus':'CLOSE','marketSessionType':'regularMarket','localTradedAt':'2026-11-27T15:30:00+09:00','delayTime':0}

class StockTests(unittest.TestCase):
    def test_codes_and_order(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'stocks.txt';p.write_text('005930\n000660\n005930\n# comment\nA071055\n379810.KS\n')
            self.assertEqual(stocks.read_codes(p),['005930','000660','071055','379810'])

    def test_names_instead_of_codes_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'stocks.txt';p.write_text('삼성전자\n')
            with self.assertRaises(ValueError):stocks.read_codes(p)

    def test_price_change_and_market_close(self):
        q=stocks.format_quote('005930',source(),dt.datetime(2026,11,27,19,tzinfo=stocks.KST))
        self.assertEqual(q['price'],'100,000원');self.assertEqual(q['change'],'+1.25%');self.assertEqual(q['status'],'정규장 마감');self.assertEqual(q['direction'],1)

    def test_negative_and_flat_change(self):
        for value,expected,direction in [('-0.07','-0.07%',-1),('0','0.00%',0)]:
            data=source();data['fluctuationsRatio']=value;q=stocks.format_quote('005930',data)
            self.assertEqual(q['change'],expected);self.assertEqual(q['direction'],direction)

    def test_newer_nxt_quote_selected(self):
        data=source();data['overMarketPriceInfo']={'overPrice':'101,000','fluctuationsRatio':'2.26','localTradedAt':'2026-11-27T18:00:00+09:00','overMarketStatus':'OPEN'}
        q=stocks.format_quote('005930',data);self.assertEqual(q['price'],'101,000원');self.assertEqual(q['change'],'+2.26%');self.assertEqual(q['status'],'NXT')

    def test_older_nxt_is_not_selected(self):
        data=source();data['overMarketPriceInfo']={'overPrice':'99,000','fluctuationsRatio':'0.24','localTradedAt':'2026-11-27T08:30:00+09:00','overMarketStatus':'CLOSE'}
        self.assertEqual(stocks.format_quote('005930',data)['price'],'100,000원')

    def test_old_day_shows_date(self):
        q=stocks.format_quote('005930',source(),dt.datetime(2026,11,28,10,tzinfo=stocks.KST))
        self.assertEqual(q['timeLabel'],'시세 11/27 15:30')

    def test_wrong_code_and_invalid_numeric_data(self):
        with self.assertRaises(ValueError):stocks.format_quote('000660',source())
        data=source();data['fluctuationsRatio']='NaN'
        with self.assertRaises(ValueError):stocks.format_quote('005930',data)

    def test_cache_is_marked_and_keeps_original_timestamp(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(stocks,'DATA',Path(directory)),patch.object(stocks,'fetch_quote',side_effect=OSError('offline')):
            quote=stocks.format_quote('005930',source());stocks.atomic_json(Path(directory)/'cache.json',{'005930':quote})
            result=stocks.collect(['005930','000660'])
            self.assertTrue(result['rows'][0]['cached']);self.assertIn('캐시',result['rows'][0]['status']);self.assertEqual(result['rows'][0]['timestamp'],quote['timestamp']);self.assertTrue(result['rows'][1]['error'])

if __name__=='__main__':unittest.main()
