"""Level 006: Meridian Intelligence appointment and briefing."""
from dataclasses import dataclass
AGENCY='agency'
NAME='Meridian Intelligence'
COVER='Meridian Research'
REWARD=(125,110)
APPOINTMENT='Appointment received: report to Meridian Research. Meet the Chief.'
BRIEFING='Chief: Welcome, Agent. Your credentials are active. Await your next assignment.'

@dataclass
class Appointment:
    visited: bool=False
    completed: bool=False

    @property
    def instruction(self):
        return 'Agent appointed - free roam' if self.completed else 'Meet the Chief inside headquarters' if self.visited else 'Report to Meridian Research'

    @property
    def progress(self):return (int(self.visited)+int(self.completed))/2

    def enter(self):
        if self.completed or self.visited:return False
        self.visited=True;return True

    def meet(self):
        if self.completed or not self.visited:return False
        self.completed=True;return True

    def snapshot(self):return dict(visited=self.visited,completed=self.completed)

    def restore(self,data):
        if not isinstance(data,dict):return
        self.completed=data.get('completed') is True
        self.visited=self.completed or data.get('visited') is True
