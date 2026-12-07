"""Desktop smoke test; run with a real display or Xvfb. No real user data."""
import importlib.machinery,importlib.util,tempfile,tkinter as tk
from pathlib import Path
from storage import Store

def run():
    loader=importlib.machinery.SourceFileLoader('city_app','main.pyw');spec=importlib.util.spec_from_loader(loader.name,loader);app=importlib.util.module_from_spec(spec);loader.exec_module(app)
    original=tk.Tk;errors=[]
    def descendants(w):
        for x in w.winfo_children():
            yield x;yield from descendants(x)
    def button(root,text):return next(w for w in descendants(root) if isinstance(w,tk.Button) and w.cget('text')==text)
    def assert_visible(root,w):
        root.update_idletasks();assert w.winfo_ismapped() and w.winfo_height()>20
        assert w.winfo_rooty()+w.winfo_height()<=root.winfo_rooty()+root.winfo_height()
    with tempfile.TemporaryDirectory() as d:
        store=Store(Path(d)/'test.sqlite3')
        def make_root():
            r=original();r.tk.call('tk','scaling',2.0)
            def steps():
                try:
                    assert_visible(r,button(r,'New player? REGISTER'));button(r,'New player? REGISTER').invoke();r.update_idletasks()
                    assert_visible(r,button(r,'CREATE ACCOUNT'))
                    if __import__('os').environ.get('CITY_CAPTURE'):
                        from PIL import ImageGrab
                        r.update();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(__import__('os').environ['CITY_CAPTURE'])
                    r.geometry('760x430');r.update_idletasks();assert_visible(r,button(r,'CREATE ACCOUNT'))
                    entries=[w for w in descendants(r) if isinstance(w,tk.Entry)];assert len(entries)==3
                    for e,value in zip(entries,['gps_test','password123','password123']):e.insert(0,value)
                    button(r,'CREATE ACCOUNT').invoke()
                except Exception as exc:errors.append(exc);r.destroy()
            r.after(250,steps);return r
        tk.Tk=make_root
        try:
            result=app.authenticate(store);assert not errors,errors;assert result and result[1]=='gps_test';assert store.login('gps_test','password123')==result
        finally:tk.Tk=original;store.close()
    print('Registration GUI: normal / reduced height / 150% scaling / account creation / login passed')
if __name__=='__main__':run()
