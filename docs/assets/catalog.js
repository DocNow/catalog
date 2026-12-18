'use strict';
(async () => {
  const $ = id => document.getElementById(id);
  const rows = new Map(Array.from($('records').rows).map(row=>[row.dataset.slug,row]));
  let data; try { const res=await fetch('data/datasets.json'); if(!res.ok) throw Error('metadata'); data=await res.json(); } catch(e){ return; }
  const subjects=$('subject'), start=$('start'), end=$('end'), search=$('search');
  let key='added', direction=-1;
  const count=new Intl.NumberFormat('en-US');
  const searchText=d=>[d.title,d.repository,d.creators.map(c=>c.name).join(' '),d.subjects.join(' '),new DOMParser().parseFromString(d.description,'text/html').body.textContent].join(' ').toLowerCase();
  data.forEach(d=>d.searchText=searchText(d));
  const val=(d,k)=>k==='dates'?d.dates[0].start:k==='creators'?d.creators[0]?.name||'':k==='subjects'?d.subjects[0]||'':d[k];
  function render(){
    const query=search.value.trim().toLowerCase(), selected=subjects.value;
    const matches=data.filter(d=>(!selected||d.subjects.includes(selected))&&d.dates.some(r=>(!start.value||r.start>=start.value)&&(!end.value||r.end<=end.value))&&(!query||d.searchText.includes(query)));
    matches.sort((a,b)=>{const x=val(a,key),y=val(b,key); return direction*(typeof x==='number'?x-y:String(x).localeCompare(String(y),'en',{sensitivity:'base'}))||a.slug.localeCompare(b.slug);});
    for(const row of rows.values()) row.hidden=true;
    for(const d of matches){const row=rows.get(d.slug);row.hidden=false;$('records').append(row);}
    $('count').textContent=count.format(matches.length)+' Records comprising '+count.format(matches.reduce((n,d)=>n+d.tweets,0))+' tweets';
    $('empty').hidden=matches.length!==0;
  }
  for(const el of [subjects,start,end,search]) el.addEventListener('input',render);
  $('reset').addEventListener('click',()=>{subjects.value='';start.value=start.defaultValue;end.value=end.defaultValue;search.value='';render();});
  for(const button of document.querySelectorAll('[data-sort]')) button.addEventListener('click',()=>{
    const next=button.dataset.sort;direction=next===key?-direction:1;key=next;
    for(const b of document.querySelectorAll('[data-sort]')){b.parentElement.setAttribute('aria-sort',b===button?(direction===1?'ascending':'descending'):'none');b.querySelector('.arrow').textContent=b===button?(direction===1?' ↑':' ↓'):'';}
    render();
  });
  $('filters').hidden=false;render();
})();
