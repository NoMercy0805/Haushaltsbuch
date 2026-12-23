"""Exercise the Android assets in isolated browser profiles, without user data."""
from pathlib import Path
import tempfile, shutil, subprocess
assets=Path('app/src/main/assets')
page=(assets/'index.html').read_text(encoding='utf8')
checks="""
  window.addEventListener('load', function(){
    const byId=id=>document.getElementById(id);
    const opened=id=>byId(id).classList.contains('open');
    function expect(ok,label){if(!ok) throw Error(label)}
    try{
      expect(!opened('whatsNewOverlay'),'first install');
      expect(nativeStorage.getItem(WHATS_NEW_KEY)===String(APP_VERSION),'first start mark');
      nativeStorage.setItem(WHATS_NEW_KEY,'202');
      maybeShowWhatsNew();
      expect(opened('whatsNewOverlay') && byId('whatsNewList').children.length===CHANGELOG.at(-1).items.length,'update');
      byId('whatsNewOkBtn').click();
      maybeShowWhatsNew();
      expect(!opened('whatsNewOverlay'),'repeat');
      byId('settingsIconBtn').click();
      expect(opened('settingsOverlay'),'settings');
      const buttons=document.querySelectorAll('#settingsOverlay [data-open-settings]');
      expect(buttons.length===7,'missing entry');
      for(const mode of ['light','dark']){
        document.documentElement.dataset.theme=mode;
        for(const btn of buttons){
          const key=btn.dataset.openSettings;
          expect(btn.clientWidth>0 && btn.scrollWidth<=btn.clientWidth+1,'overflow '+key);
          btn.click();
          const sub='settingsSubOverlay-'+key;
          expect(opened(sub),'open '+key);
          if(key==='historie'){
            expect(byId('historieList').children.length===CHANGELOG.length,'archive');
            byId('showLatestWhatsNewBtn').click();
            expect(opened('whatsNewOverlay'),'manual');
            window.closeAnyOpenOverlay();
            expect(opened(sub),'back to archive');
          }
          byId(sub).querySelector('[data-back-settings]').click();
          expect(opened('settingsOverlay'),'back '+key);
        }
      }
      document.title='PASS';
    }catch(error){document.title='FAIL '+error.message}
  });
"""
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for js in assets.glob('*.js'):
        shutil.copy(js,root/js.name)
    (root/'app.html').write_text(page.replace('  init();\n})();','  init();\n'+checks+'\n})();'),encoding='utf8')
    path=root/'test.html'
    for width in (320,360,412):
        path.write_text(f'<title>Waiting</title><iframe src="app.html" width="{width}" height="780"></iframe><script>window.onload=()=>document.title=document.querySelector("iframe").contentDocument.title</script>')
        proc=subprocess.run(['google-chrome','--headless','--disable-gpu','--allow-file-access-from-files','--disable-background-networking','--user-data-dir='+tmp+'/profile'+str(width),'--dump-dom',path.as_uri()],capture_output=True,text=True,timeout=40,check=True)
        if '<title>PASS</title>' not in proc.stdout:
            raise RuntimeError(proc.stdout[:200]+proc.stderr[-500:])
        print('Settings and update tests passed',width)
