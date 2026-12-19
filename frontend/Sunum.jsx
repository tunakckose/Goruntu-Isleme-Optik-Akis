import React,{useState,useEffect} from 'react'
import {course} from './Progress'

export function Job({id}){
  const [state,set]=useState(null)
  useEffect(()=>{
    let active=true
    async function poll(){
      try{
        const res=await fetch('/api/islem/'+id)
        const value=res.ok?await res.json():null
        if(active)set(value)
      }catch{if(active)set(null)}
    }
    const timer=setInterval(poll,600)
    poll()
    return ()=>{active=false;clearInterval(timer)}
  },[id])
  return <aside className="job notice" role="status">
    {state?.iptal?'İptal ediliyor…':state?.asama||'Video gönderiliyor…'}
    {state?.toplam>0&&<><progress value={state.kare} max={state.toplam}/>{state.kare} / {state.toplam}</>}
    {state&&!state.iptal&&state.asama!=='Kaydediliyor'&&<button className="link" onClick={async()=>{
      try{const res=await fetch('/api/islem/'+id,{method:'DELETE'})
        if(res.ok)set(await res.json())
      }catch{set(null)}
    }}>Analizi iptal et</button>}
  </aside>
}

function Comparison({rows,tests}){
  const groups=new Map()
  for(const row of rows){
    if(!row.sporcu_id||row.sonraki||row.kalite==='Yetersiz'||row.test==='serbest')continue
    const key=JSON.stringify([row.test,row.rota,row.mesafe_m,row.destek_ayagi,row.turlar?.map(t=>[t.yon,t.tek_yon_m])])
    if(!groups.has(key))groups.set(key,new Map())
    const group=groups.get(key),prev=group.get(row.sporcu_id)
    if(!prev||(row.test==='cmj'?prev.sure<row.sure:prev.sure>row.sure))group.set(row.sporcu_id,row)
  }
  const common=[...groups.values()].filter(g=>g.size>1)
  return common.length?common.map((group,i)=>{
    const items=[...group.values()],jump=items[0].test==='cmj'
    return <div key={i}><h3>{course(items[0],tests)}</h3>
      {items.sort((a,b)=>jump?b.sure-a.sure:a.sure-b.sure).map(row=>
        <p className="row" key={row.sporcu_id}>{row.ad} {row.takim} · {row.kalite||'Kontrol edilmedi'}
          <b>{(jump?100*9.80665*row.sure**2/8:row.sure).toLocaleString('tr-TR')}{jump?' cm':' sn'}</b></p>)}
    </div>
  }):<p>Ortak parkurda en az iki sporcuya ölçüm ata.</p>
}

export function Tools({trash,toggle,rows,tests}){
  const [backup,set]=useState('')
  async function save(){
    set('Yedekleniyor…')
    try{
      const res=await fetch('/api/yedek',{method:'POST'})
      if(!res.ok)throw Error()
      set('Yedeklendi · '+(await res.json()).dosya)
    }catch{set('Yedek oluşturulamadı. Disk alanını ve dosya erişimini kontrol et.')}
  }
  return <section className="panel tools">
    <div className="row"><button className="link" onClick={toggle}>{trash?'Aktif kayıtlara dön':'Çöp kutusu'}</button>
      <button className="link" disabled={backup==='Yedekleniyor…'} onClick={save}>Arşivi yedekle</button>
      <button className="link" onClick={()=>window.print()}>Yazdır / PDF</button></div>
    {backup&&<p role="status">{backup}</p>}
    {!trash&&<details><summary>Sporcuları karşılaştır</summary>
      <p>Tüm arşivde aynı parkurdaki en iyi güncel sonuçlar. Yetersiz ve serbest ölçümler hariç. Mesafesi bilinmeyen parkurları doğrula.</p>
      <Comparison rows={rows} tests={tests}/>
    </details>}
  </section>
}

export function Summary({rows,profiles,tests}){
  const active=rows.filter(r=>!r.sonraki)
  const demo=['Deniz','Ege'].map((ad,i)=>({ad,sporcu_id:String(i),test:'sprint',mesafe_m:10,sure:1.92+i*.15,kalite:'Örnek'}))
  return <details className="tools panel"><summary>{profiles.length} sporcu · {active.length} ölçüm · {active.filter(r=>r.kalite==='Yetersiz').length} yetersiz ölçüm</summary>
    <p>Son ölçüm · {active.length?course(active[0],tests):'Henüz yok'}</p>
    <h2>Sunum örneği</h2><p>Bu iki sporcu ve süreleri kurgusaldır. Arşive kaydedilmez.</p>
    <Comparison rows={demo} tests={tests}/>
  </details>
}
