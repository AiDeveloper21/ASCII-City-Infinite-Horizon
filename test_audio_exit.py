import math, unittest, wave
from unittest.mock import MagicMock, patch
from types import SimpleNamespace
from audio import Audio, ROOT, WindowsBackend
from driving import SCHOOL, ENTRY, PARK
from game import Game, Agent, clear_position
import interiors as indoor

class AudioExitTests(unittest.TestCase):
    def passed(self):
        g=Game(dict(x=SCHOOL[0],y=SCHOOL[1],stage=5,elapsed=0));g.agents=[]
        g.interact();g.interact();v=g.driving;v.stage=4;v.gate=5;v.x,v.y=PARK;v.heading=math.pi;g.x,g.y=PARK;g.credits=250;g.xp=220
        return g
    def test_exit_route_on_foot(self):
        g=self.passed();self.assertTrue(g.interact());self.assertEqual(g.target,ENTRY)
        # Walk west of the parked car and north, using simulation movement.
        for target in ((35.4,g.y),ENTRY):
            for _ in range(600):
                dx,dy=target[0]-g.x,target[1]-g.y
                if math.hypot(dx,dy)<.13:break
                g.update(.025,set(),(dx,dy))
            else:self.fail('Exit route blocked')
        self.assertTrue(g.interact());self.assertFalse(g.driving.campus);self.assertEqual(g.target, indoor.ROOMS['safehouse'].approach);self.assertEqual((g.credits,g.xp),(250,220))
    def test_exit_save_reload(self):
        g=self.passed();g.interact();g=Game(g.snapshot());self.assertEqual(g.target,ENTRY)
        g.x,g.y=ENTRY;g.interact();g=Game(g.snapshot());self.assertFalse(g.driving.campus);self.assertEqual(g.target, indoor.ROOMS['safehouse'].approach);self.assertEqual(g.credits,250)
    def test_city_exit_avoids_npc(self):
        g=self.passed();g.interact();g.x,g.y=ENTRY;g.agents=[Agent(*SCHOOL,'#ffffff')];self.assertTrue(g.interact());self.assertTrue(clear_position(g.x,g.y,[SCHOOL]))
    def test_sound_assets(self):
        for name in ('idle','engine_low','engine_high','ambient','step1','step2','collision','door','checkpoint','success','retry','exit','horn'):
            with wave.open(str(ROOT/(name+'.wav')),'rb') as f:
                self.assertEqual((f.getframerate(),f.getnchannels(),f.getsampwidth()),(22050,1,2));self.assertGreater(f.getnframes(),0)
    def test_audio_events_and_mute(self):
        b=MagicMock();a=Audio(b);g=self.passed();a.update(g);b.bed.assert_called_with('idle');g.driving.speed=2.5;a.update(g);b.bed.assert_called_with('engine_high');a.effect('horn');b.effect.assert_called_with('horn');a.toggle();b.stop.assert_called();b.effect.reset_mock();a.effect('success');b.effect.assert_not_called();a.toggle();g.interact();g.elapsed=3;g.moving=True;a.update(g);b.bed.assert_called_with('ambient');b.effect.assert_called();a.update(g,paused=True);b.stop.assert_called();a.close();b.close.assert_called_once()
    def test_audio_device_failure_nonfatal(self):
        b=MagicMock();b.bed.side_effect=RuntimeError('no sound');a=Audio(b);a.update(self.passed());self.assertFalse(a.available)
    def test_windows_wav_backend_simulated(self):
        w=SimpleNamespace(SND_FILENAME=1,SND_ASYNC=2,SND_NODEFAULT=4,SND_LOOP=8,PlaySound=MagicMock())
        with patch.dict('sys.modules',{'winsound':w}),patch('audio.time.monotonic',return_value=1):
            b=WindowsBackend();b.bed('idle');w.PlaySound.assert_called_with(str(ROOT/'idle.wav'),15);b.effect('checkpoint');w.PlaySound.assert_called_with(str(ROOT/'checkpoint.wav'),7);b.bed('idle');self.assertEqual(w.PlaySound.call_count,2)
        with patch('audio.time.monotonic',return_value=3):b.bed('idle');w.PlaySound.assert_called_with(str(ROOT/'idle.wav'),15);b.close();w.PlaySound.assert_called_with(None,0)
