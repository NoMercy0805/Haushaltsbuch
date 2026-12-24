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
      function verifyHeroes(){
        applyCardCleanHeroLayout();
        const cards=document.querySelectorAll('.hero-sticky-wrap > .hero-card');
        expect(cards.length===7,'hero count '+cards.length);
        const host=document.createElement('div');
        host.style.cssText='position:absolute;top:0;left:0;width:calc(100vw - 32px)';
        document.body.appendChild(host);
        for(const card of cards){
          const wrap=document.createElement('div');
          wrap.className='hero-sticky-wrap';
          wrap.appendChild(card.cloneNode(true));
          host.appendChild(wrap);
        }
        for(const mode of ['light','dark']){
          document.documentElement.dataset.theme=mode;
          const ref=host.querySelector('#loanSummary');
          expect(ref.offsetHeight>160,'reference height '+ref.offsetHeight);
          host.querySelectorAll('.hero-card').forEach(card=>{
            const ring=card.querySelector('.cc-hero-heading .loan-summary-progress');
            expect(ring && ring.offsetWidth>=76 && !/NaN|undefined|Infinity/.test(ring.textContent),'ring '+card.id);
            expect(card.offsetHeight===ref.offsetHeight && card.offsetWidth===ref.offsetWidth,'size '+card.id+' '+card.offsetHeight+' vs '+ref.offsetHeight);
            expect(card.scrollWidth<=card.clientWidth+1 && card.scrollHeight<=card.clientHeight+1,'overflow '+card.id+' '+[card.scrollWidth,card.clientWidth,card.scrollHeight,card.clientHeight]);
          });
        }
        host.remove();
      }
      verifyHeroes();
      state.income=[{id:'pay',name:'Lohn',amount:2000}];
      state.fixedExpenses=[{id:'rent',name:'Miete',amount:1000}];
      state.loans=[{id:'test',name:'Test',originalAmount:2000,remainingBalance:1000,monthlyPayment:100}];
      state.variableContributions=[{id:'abc',date:todayISO(),amount:200}];
      state.variablePayments=[{id:'def',date:todayISO(),amount:50}];
      state.openInvoices=[{id:'bill',name:'Test',dueDate:todayISO(),amount:40,paid:false}];
      state.variableCosts=[{id:'var',name:'Beispiel',monthlyAmount:100,actualAmount:80,interval:'monatlich',dueMonth:1,dueYear:2027}];
      const end=new Date();end.setDate(end.getDate()+17);
      state.contracts=[{id:'cts',name:'Mustervertrag',start:todayISO(),end:[end.getFullYear(),String(end.getMonth()+1).padStart(2,'0'),String(end.getDate()).padStart(2,'0')].join('-'),notice:'1w',status:'aktiv'}];
      contractsUi.render();
      expect(byId('contractSummary').querySelector('.loan-summary-progress strong').textContent==='10','deadline');
      renderUebersicht();renderVariabel();renderKredite();renderTilgungsplan();
      verifyHeroes();
      for(const [key,pct] of Object.entries({fixed:60,vc:20,pot:25,loan:50,invoice:100})){
        const value=byId(key+'Summary').querySelector('.loan-summary-progress strong').textContent;
        expect(value===pct+' %',key+' '+value);
      }
      function checkPaid(label,percentage){
        renderTilgungsplan();
        applyCardCleanHeroLayout();
        const ring=byId('tilgungSummary').querySelector('.loan-summary-progress');
        expect(ring.querySelector('strong').textContent===label,'paid count '+label);
        const fill=ring.querySelector('.loan-ring-fill');
        expect(percentage ? fill && fill.style.getPropertyValue('--loan-ring-tip')===(8+percentage*3.6).toFixed(2)+'deg' : !fill,'arc '+label);
      }
      checkPaid('0 von 1',0);
      state.loans=Array.from({length:5},(_,i)=>({...state.loans[0],id:'loan'+i,remainingBalance:i<2?0:1000}));
      checkPaid('2 von 5',40);
      verifyHeroes();
      state.loans.forEach(l=>l.remainingBalance=0);
      checkPaid('5 von 5',100);
      state.loans=[];
      checkPaid('–',0);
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
