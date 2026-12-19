"""Offline regression checks for the campaign engine. No client assets needed."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import numpy as np

SKILL=Path(__file__).resolve().parents[1]/"skills"/"brand-motion"
sys.path.insert(0,str(SKILL/"scripts"))
from concept import concepts,timeline,STYLES
from director import build,validate
from pulse import design,TONES,scan
from stage import frame,state
from sound import write,SR

class Campaign(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.c=json.loads((SKILL/"assets/campaign.json").read_text(encoding="utf-8"))
        self.c.update(hooks=self.c["copy"]["fr"]["hooks"],variant=0)
        self.score=dict(sections=[],hits=[],energy=[],bass=[])
    def test_art(self):
        for style in STYLES:
            self.c["style"]=style
            plan=build(self.c,self.root,concepts(self.c,{})["ideas"][0],"fr",self.score)
            def draw(i,t):
                return frame(self.c,self.root,plan[max(0,i-1)],plan[i],t,self.score,90,160)
            self.assertLess(float(np.mean(abs(draw(0,0).astype(float)-draw(-1,8)))),1,style)
            self.assertGreater(draw(2,plan[2]["start"]+.12).std(),10)
    def test_custom(self):
        self.c.update(scenes=[dict(id="open",text={"fr":"Début"}),dict(id="end",text="Fin",scale=1.3,contact=3)])
        plan=build(self.c,self.root,concepts(self.c,{})["ideas"][0],"fr",self.score)
        self.assertEqual(len(plan),3)
        self.assertAlmostEqual(state(*plan[:2],3)[3],1.3)
        self.assertEqual(plan[-1]["text"],"Début")
    def test_preference(self):
        old=concepts(self.c,{})["ideas"][0]
        self.assertNotEqual(concepts(self.c,dict(history=[old["fingerprint"]]))["selected"],0)
    def test_consent(self):
        for edit in (dict(music=""),dict(audio_loop=True),dict(rhythm=""),dict(ratios=["0:0"])):
            with self.assertRaises(ValueError):
                validate(dict(self.c,**edit))
    def test_sfx(self):
        for k in list(TONES)+["sweep","suction","swoosh","reverse","water","glitch","paper","signature",
                              "sub","impact","whoosh","ui","riser"]:
            y=design([dict(kind=k,length=.12,at=0,db=-8)],SR//4,123)
            self.assertTrue(np.isfinite(y).all() and .1<abs(y).max()<1,k)
    def test_music(self):
        events=[dict(kind="impact",length=.17,at=i/2,db=-6) for i in range(24)]
        song=self.root/"song.wav"
        write(song,design(events,SR*12,56))
        analysis=scan(song,3,"auto","normal")
        self.assertEqual(len(analysis["candidates"]),3)
        self.assertTrue(all(0<=c["start"]<=9 for c in analysis["candidates"]))
        with self.assertRaises(ValueError):
            scan(song,5,10,"normal")
    def test_render_and_reuse(self):
        project=self.root/"movie"
        def run(*args):
            sp.run([sys.executable,str(SKILL/"scripts/director.py"),*args],
                   env=dict(os.environ,BRAND_MOTION_HOME=str(self.root/"prefs")),check=True)
        run("init",str(project))
        file=project/"campaign.json"
        run("preview",str(file),"--simulate")
        cfg=json.loads(file.read_text())
        cfg["copy"]["fr"]["proof"]="Nouveau texte"
        file.write_text(json.dumps(cfg))
        run("preview",str(file))
        jobs=list((project/"renders").iterdir())
        logs=[json.loads((d/"cache.json").read_text()) for d in jobs]
        self.assertEqual(max(log.count(["scene","hit"]) for log in logs),3)
        for job in jobs:
            folder=job/"fr-1"/"draft-9x16"
            self.assertTrue((folder/"review.md").exists())
            self.assertEqual(ET.parse(folder/"film.xml").findtext("./sequence/duration"),"192")
            self.assertFalse(json.loads((folder/"review.json").read_text())["errors"])
        run("remember",str(file))
        self.assertTrue((self.root/"prefs/preferences.json").exists())

if __name__=="__main__":
    unittest.main()
