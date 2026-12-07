import unittest
from datetime import datetime
from daylight import local_daylight, EnvironmentLighting, StreetLamp


def at(hour,minute=0):return datetime(2026,12,7,hour,minute)


class DaylightTests(unittest.TestCase):
    def test_day_night_boundaries(self):
        for h,m,phase,on in [(0,0,'NIGHT',True),(5,59,'NIGHT',True),(6,0,'DAWN',True),(6,29,'DAWN',True),(6,30,'DAWN',False),(7,0,'DAY',False),(17,59,'DAY',False),(18,0,'DUSK',False),(18,30,'DUSK',True),(19,0,'NIGHT',True),(23,59,'NIGHT',True)]:
            s=local_daylight(at(h,m));self.assertEqual((s.phase,s.lamps_on),(phase,on))
    def test_dawn_dusk_smooth(self):
        dawn=[local_daylight(at(6,m)).sun for m in range(60)]
        dusk=[local_daylight(at(18,m)).sun for m in range(60)]
        self.assertEqual(dawn,sorted(dawn));self.assertEqual(dusk,sorted(dusk,reverse=True));self.assertAlmostEqual(dawn[30],.5)
    def test_night_darker_than_day(self):
        day=local_daylight(at(12));night=local_daylight(at(0));self.assertTrue(all(a>b for a,b in zip(day.lower,night.lower)));self.assertTrue(all(a>b for a,b in zip(day.upper,night.upper)))
    def test_clock_display(self):self.assertEqual(local_daylight(at(3,5)).clock,'03:05')
    def test_renderer_and_lamp_switch(self):
        import vtk
        r=vtk.vtkRenderer();base=[vtk.vtkLight() for _ in range(3)]
        for l in base:r.AddLight(l)
        lamps=[StreetLamp((x,0,2.6),vtk.vtkActor()) for x in (0,3,6,9,12,30)]
        time=[at(12)];env=EnvironmentLighting(r,lamps,base,lambda:time[0])
        env.update(0,0);self.assertTrue(r.GetUseImageBasedLighting());self.assertFalse(any(l.GetSwitch() for l in env.spots));self.assertTrue(lamps[0].bulb.GetProperty().GetLighting())
        time[0]=at(22);env.update(0,0);self.assertFalse(r.GetUseImageBasedLighting());self.assertEqual(sum(l.GetSwitch() for l in env.spots),4);self.assertFalse(lamps[0].bulb.GetProperty().GetLighting());self.assertEqual(env.spots[0].GetPosition(),(0.,0.,2.6))
        env.update(30,0);self.assertEqual(env.spots[0].GetPosition(),(30.,0.,2.6));self.assertEqual(sum(l.GetSwitch() for l in env.spots),1)
        env.update(0,0,indoor=True);self.assertTrue(r.GetUseImageBasedLighting());self.assertFalse(any(l.GetSwitch() for l in env.spots))
        time[0]=at(12);env.update(0,0,indoor=True,haunted=True);self.assertFalse(r.GetUseImageBasedLighting());self.assertEqual(base[0].GetIntensity(),.70)
        env.update(0,0);self.assertTrue(r.GetUseImageBasedLighting());self.assertTrue(lamps[0].bulb.GetProperty().GetLighting())

if __name__=='__main__':unittest.main()
