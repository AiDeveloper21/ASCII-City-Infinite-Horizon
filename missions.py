"""Read-only mission journal and transition notifications. No reward or save mutation."""
from dataclasses import dataclass
from collections import deque
from time import monotonic
from agency import APPOINTMENT

NAMES=('First Steps','License to Drive','Corner Courier','Ghost Response','Nightfall','Secret Appointment','Undercover in Ridgeview','The Voss Estate','The Supernatural Invasion')
@dataclass(frozen=True)
class MissionRow:
    title: str
    state: str
    done: int
    total: int
    next: str


def journal(g):
    v,c,h,n=g.driving,g.courier,g.hunt,g.horror
    raw=[(g.completed,g.stage,5,('Leave apartment','Reach street marker 1','Reach street marker 2','Reach street marker 3','Reach safehouse')[min(g.stage,4)]),
         (v.stage==4,min(8,int(v.stage>=1)+int(v.stage>=2)+v.gate+int(v.stage==4)),8,v.instruction),
         (c.completed,c.collected+c.delivered+int(c.completed),7,c.instruction),
         (h.completed,int(h.joined)+h.captured+int(h.deposited),5,h.instruction),
         (n.completed,n.captured+int(n.deposited),4,n.instruction),
         (g.agency.completed,int(g.agency.visited)+int(g.agency.completed),2,g.agency.instruction),
         (g.spy.completed,g.spy.stage,9,g.spy.instruction),
         (g.mansion.completed,g.mansion.stage,5,g.mansion.instruction),
         (g.invasion.completed,int(g.invasion.diamond)+len(g.invasion.met),3,g.invasion.instruction)]
    rows=[];unlocked=True
    for i,(passed,done,total,hint) in enumerate(raw):
        state='LOCKED' if not unlocked else 'COMPLETED' if passed else 'INCOMPLETE'
        rows.append(MissionRow(NAMES[i],state, total if state=='COMPLETED' else done if unlocked else 0,total,
                              'All objectives complete' if state=='COMPLETED' else hint if unlocked else 'Complete previous mission'))
        unlocked=unlocked and passed
    return tuple(rows)


def detail(g):
    rows=journal(g)
    i=next((i for i,r in enumerate(rows) if r.state=='INCOMPLETE'),None)
    if i is None:return 'Level 010 unlocked','All nine available missions completed. Free roam.'
    r=rows[i]
    if i==1 and g.driving.damage:return 'Driving test incomplete','Vehicle damaged. Press R to retry.'
    if i==4 and g.horror.enemies:return 'Nightfall encounter incomplete',f'{len(g.horror.enemies)} ghosts remaining in this encounter.'
    if i==7 and g.room in __import__('mansion').FLOORS and g.mansion.guards and g.health<=35:return 'Mission incomplete - critical health','Defeat remaining guards. Respawn at this floor if defeated.'
    if i>=3 and g.health<=35:return 'Mission incomplete - critical health','Press J for hospital navigation.'
    if i==2 and g.driving.campus:return 'Corner Courier incomplete','Leave the driving academy to start the courier mission.'
    return f'{i+1:03d} {r.title} - INCOMPLETE',r.next

@dataclass(frozen=True)
class Notice:
    title:str
    body:str
    color:str='#65d8b6'

class MissionNotices:
    def __init__(self,g):
        self.rows=journal(g);self.money=(g.credits,g.xp);self.damage=g.driving.damage;self.wave=g.horror.wave_captured
        self.queue=deque();self.current=None;self.until=0;self.attempts=g.spy.pursuit.attempts
    def poll(self,g,now=None):
        now=monotonic() if now is None else now
        rows=journal(g);reward=(g.credits-self.money[0],g.xp-self.money[1]);earned=f' +{reward[0]} CR / +{reward[1]} XP' if reward[0]>0 or reward[1]>0 else ''
        events=[]
        for i,(old,new) in enumerate(zip(self.rows,rows)):
            if old.state!='COMPLETED' and new.state=='COMPLETED':
                events.append(Notice(f'MISSION {i+1:03d} COMPLETED',new.title+(' - '+earned.strip() if earned else ' - all objectives passed')))
                if i==7:events.append(Notice('PORTAL BREACH / LEVEL 009 UNLOCKED','Creatures have crossed over. Find the Protection Diamond first.','#ff8c89'))
            elif i==7 and old.state=='LOCKED' and new.state=='INCOMPLETE':
                events.append(Notice('NEW MISSION AVAILABLE','Speak to the Chief about Voss Estate.','#e7c777'))
            elif i==6 and old.state=='LOCKED' and new.state=='INCOMPLETE':
                events.append(Notice('CLASSIFIED ASSIGNMENT','Meet the Chief for your Ridgeview assignment.','#e7c777'))
            elif i==5 and old.state=='LOCKED' and new.state=='INCOMPLETE':
                events.append(Notice('AGENCY APPOINTMENT',APPOINTMENT,'#e7c777'))
            elif old.state=='INCOMPLETE' and new.state=='INCOMPLETE' and new.done>old.done:
                if i==8 and old.done==0 and g.invasion.diamond:events.append(Notice('PROTECTION DIAMOND ACQUIRED','Creatures are repelled. Find the Sorcerer Supreme.','#65e7e2'))
                else:events.append(Notice('OBJECTIVE COMPLETED',f'{new.title}: {new.done}/{new.total}'+earned))
        if g.horror.wave_captured>self.wave and not events:
            events.append(Notice('GHOST CONTAINED',f'{len(g.horror.enemies)} ghosts still remain.','#e7c777'))
        if self.damage==0 and g.driving.damage>0 and rows[1].state=='INCOMPLETE':
            events.append(Notice('DRIVING TEST INCOMPLETE','Vehicle damaged. Press R to retry.','#ff7c78'))
        if g.spy.pursuit.attempts>self.attempts and rows[6].state=='INCOMPLETE':
            events.append(Notice('PURSUIT INCOMPLETE','Chase restarted. Follow the gold checkpoints.','#ff7c78'))
        self.attempts=g.spy.pursuit.attempts
        self.rows=rows;self.money=(g.credits,g.xp);self.damage=g.driving.damage;self.wave=g.horror.wave_captured
        # Give completed missions priority over any older checkpoint alerts.
        for event in events:
            if event.title.startswith('MISSION '):
                self.queue.clear();self.current=event;self.until=now+5
            else:self.queue.append(event)
        while len(self.queue)>5:self.queue.popleft()
        if self.current is None or now>=self.until:
            self.current=self.queue.popleft() if self.queue else None;self.until=now+3.5
        return self.current
