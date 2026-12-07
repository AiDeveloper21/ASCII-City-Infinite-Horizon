"""Exercise the actual play loop with simulated desktop key events."""
import importlib.machinery, importlib.util, unittest
from unittest.mock import patch, MagicMock
from types import SimpleNamespace
from controls import Keyboard, VK

loader=importlib.machinery.SourceFileLoader('desktop_main','main.pyw')
spec=importlib.util.spec_from_loader(loader.name,loader)
app=importlib.util.module_from_spec(spec);loader.exec_module(app)

class ExitTests(unittest.TestCase):
    def run_game(self,keys,fail_first=False):
        store=MagicMock();store.load.return_value=None
        if fail_first:store.save.side_effect=[OSError('disk busy'),None,None]
        window=MagicMock();ir=MagicMock();ir.GetDone.return_value=False
        scene=MagicMock();scene.angle=0;scene.paused=False
        keyboard=MagicMock();keyboard.held.side_effect=keys
        with patch('vtk.vtkRenderWindow',return_value=window),patch('vtk.vtkRenderWindowInteractor',return_value=ir),patch('graphics.Scene',return_value=scene),patch('controls.Keyboard',return_value=keyboard),patch('display_settings.choose_display',return_value=((1280,720),'balanced',False)),patch('time.sleep'):
            result=app.play(store,(1,'tester'))
        window.Finalize.assert_called_once();self.assertTrue(store.save.called)
        return result,store,scene
    def test_f9_saves_and_exits(self):
        result,store,_=self.run_game([{'f9'}]);self.assertFalse(result);self.assertEqual(store.save.call_args.args[0],1)
    def test_f10_returns_to_login(self):
        result,_,_=self.run_game([{'f10'}]);self.assertTrue(result)
    def test_pause_then_exit(self):
        result,_,scene=self.run_game([{'escape'},set(),{'f9'}]);self.assertFalse(result);self.assertTrue(scene.paused)
    def test_save_failure_prevents_immediate_exit(self):
        result,store,scene=self.run_game([{'f9'},set(),{'f9'}],True);self.assertFalse(result);self.assertGreaterEqual(store.save.call_count,3);self.assertTrue(scene.paused)
    def test_windows_f9_polling(self):
        k=Keyboard();k.user32=SimpleNamespace(FindWindowW=lambda *a:17,GetForegroundWindow=lambda:17,GetAsyncKeyState=lambda code:0x8000 if code==VK['f9'] else 0);self.assertEqual(k.held(),{'f9'})
