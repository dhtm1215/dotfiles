import importlib.util
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('open_iterm',ROOT/'open_iterm.py')
tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)

class FinderITermTests(unittest.TestCase):
    def test_selected_folder(self):
        with tempfile.TemporaryDirectory() as folder:self.assertEqual(tool.directory_for(folder),Path(folder))

    def test_selected_file_uses_parent(self):
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'자료.txt';file.write_text('test');self.assertEqual(tool.directory_for(file),Path(folder))

    def test_missing_path(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):tool.directory_for(Path(folder)/'not-present')

    def test_new_session_only(self):
        self.assertIn('create tab with default profile',tool.ITERM_SCRIPT)
        self.assertIn('create window with default profile',tool.ITERM_SCRIPT)
        self.assertNotIn('write text',tool.ITERM_SCRIPT)

    def test_quotes_unicode_and_shell_metacharacters(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);directory=root/'''한글 space ' " $(touch OOPS); tab\tnewline\n''';directory.mkdir()
            shell=root/'fake-shell';shell.write_text('#!/bin/sh\n/bin/pwd\n');shell.chmod(0o700)
            command=tool.shell_command(directory,str(shell))
            result=subprocess.run(shlex.split(command),capture_output=True,text=True,check=True)
            self.assertEqual(result.stdout,str(directory)+'\n');self.assertFalse((root/'OOPS').exists())

if __name__=='__main__':unittest.main()
