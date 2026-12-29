{
  // Referral attribution: keep ?ref= and UTM tags for 90 days so later visits still count.
  const KEY='liibg_ref',DAYS=90,q=new URLSearchParams(location.search);
  const read=()=>{try{const v=JSON.parse(localStorage.getItem(KEY)||'null');return v&&Date.now()-v.t<DAYS*864e5?v:null}catch(e){return null}};
  let ref=read();
  const fresh={ref_code:q.get('ref')||'',source:q.get('utm_source')||'',medium:q.get('utm_medium')||'',campaign:q.get('utm_campaign')||'',landing:location.pathname,t:Date.now()};
  if(fresh.ref_code||fresh.source){if(!ref)ref=fresh;try{localStorage.setItem(KEY,JSON.stringify(ref))}catch(e){}}
  window.dataLayer=window.dataLayer||[];
  // Sends each event to GA4 through gtag (set up in the page head). Skipped when ?notrack=1 was used.
  const push=(event,p={})=>{if(window.LIIBG_NOTRACK||typeof window.gtag!=='function')return;window.gtag('event',event,Object.assign({ref_code:ref?.ref_code||''},p));};
  if(fresh.ref_code||fresh.source)push('referral_landing',{source:fresh.source,medium:fresh.medium,campaign:fresh.campaign});
  document.querySelectorAll('[data-cta]').forEach(a=>a.addEventListener('click',()=>push('cta_click',{cta_location:a.dataset.cta})));
  document.querySelectorAll('a[href^="mailto:"]').forEach(a=>a.addEventListener('click',()=>push('email_click')));
  const f=document.getElementById('sponsor-form');
  if(f){
    let started=false;
    f.addEventListener('input',()=>{if(!started){started=true;push('form_start',{form_name:'sponsor_inquiry'})}});
    const set=(id,v)=>{const e=document.getElementById(id);if(e)e.value=v||''};
    set('f-ref',ref?.ref_code);set('f-source',ref?.source);set('f-campaign',ref?.campaign);set('f-landing',ref?.landing||location.pathname);
    f.addEventListener('submit',e=>{
      e.preventDefault();
      if(!f.reportValidity())return;
      const status=(f.querySelector('input[name=presented]:checked')||{}).value||'not_sure';
      push('generate_lead',{sponsor_status:status,source:ref?.source||'direct'});
      // No form backend yet: the request goes out from the sender's own email app to the site inbox.
      const v=n=>(f.elements[n]&&f.elements[n].value)||'';
      const body=['Name: '+v('name'),'Email: '+v('email'),'Firm: '+v('firm'),'Role: '+v('role'),'Company and expected raise: '+v('deal'),'Presented before: '+status,'','Ref: '+(v('ref_code')||'none')+' / '+(v('utm_source')||'direct')+' / '+(v('utm_campaign')||'')+' / '+v('landing_page')].join('\n');
      document.getElementById('f-ok').style.display='block';
      location.href='mailto:dinners@longislandinvestmentbanking.com?subject='+encodeURIComponent('Dinner request: '+(v('firm')||v('name')))+'&body='+encodeURIComponent(body);
    });
  }
}
