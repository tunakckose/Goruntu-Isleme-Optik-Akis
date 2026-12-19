import React,{useState,useEffect} from 'react'
import {Film} from 'lucide-react'

export const salon={
  cmj:{file:'CMJ.mp4',title:'CMJ',brief:'Dikey sıçrama',guide:'Önden veya yandan çek. Ayaklar, kalça ve omuzlar görünür olsun. Sıçramadan önce ve inişten sonra kısa bir süre bekle.',fields:[]},
  lateral:{file:'lateral shuffle 2.mp4',title:'Lateral Shuffle 2',brief:'Dikdörtgen parkur',guide:'Sağ arkadan başla. Sol arka, sol ön, sağ ön ve sağ arkaya ilerle. Aynı yolu ters sırada dön. Dört koni ve sporcunun gövdesi görünsün.',fields:['Uzun kenar (m)','Kısa kenar (m)'],defaults:{mesafe:'5.25',ikinci:'2.06'}},
  kombine:{file:'lateral shuffle+10m sprint.mp4',title:'Yan adım + sprint',brief:'Lateral Shuffle + 10 m',guide:'Ortadan sağa yan adımla ilerle, sağda yön değiştirip soldaki sarı koniye sprint at. Gövde ve bitiş konisi görünsün.',fields:['Yan adım (m)','Sprint (m)'],defaults:{mesafe:'5',ikinci:'10'}},
  shuttle:{file:'shuttle run.mp4',title:'Shuttle Run',brief:'Merkezden 5–10–5',guide:'Ortadan sağa, sonra sola koş. Merkezden tekrar geçerek bitir. Gövde ve merkez konisi görünsün.',fields:['Komşu koniler arası (m)'],defaults:{mesafe:'5'}}
}
export function labels(test,n=6){
  if(test==='cmj')return Array.from({length:n},(_,i)=>(1+Math.floor(i/2))+'. '+(i%2?'iniş':'ayrılma'))
  if(test==='lateral')return ['Çıkış','Sol arka','Sol ön','Sağ ön','Sağ arka','Sağ ön dönüş','Sol ön dönüş','Sol arka dönüş','Bitiş']
  if(test==='kombine')return ['Çıkış','Sprint başlangıcı','Bitiş']
  return ['Çıkış','Sağ dönüş','Sol dönüş','Bitiş']
}

export function Sample({test,choose,error}){
  const [busy,set]=useState(null)
  useEffect(()=>{
    if(!busy)return
    const controller=new AbortController()
    async function load(){
      try{
        const res=await fetch('/api/ornek/'+test+(busy===2?'?ikinci=true':''),{signal:controller.signal})
        if(!res.ok)throw Error()
        const data=await res.blob()
        if(!controller.signal.aborted)choose(new File([data],busy===2?'cmj 2.mp4':salon[test].file,{type:'video/mp4'}))
      }catch{
        if(!controller.signal.aborted)error('Kayıt açılamadı. Videolar klasöründen dosyayı seç.')
      }finally{if(!controller.signal.aborted)set(false)}
    }
    load()
    return ()=>controller.abort()
  },[busy,test])
  return <>{[salon[test].file,...(test==='cmj'?['cmj 2.mp4']:[])].map((name,i)=>
    <button key={name} type="button" className="sample" disabled={!!busy} onClick={()=>set(i+1)}>
      <Film size={18}/><span>{busy===i+1?'Açılıyor…':'Videolar klasöründen aç'}<small>{name}</small></span>
    </button>)}</>
}

export function CourseFields({test,opts,change}){
  const a=+opts.mesafe,b=+opts.ikinci
  const total=test==='lateral'?4*(a+b):test==='shuttle'?4*a:a+b
  return <>
    <p className="angleHelp">{salon[test].guide}</p>
    {salon[test].fields.map((name,i)=>{
      const key=i?'ikinci':'mesafe'
      return <label key={key}>{name}<input type="number" min=".01" max="1000" step="any" required value={opts[key]} onChange={e=>change(key,e.target.value)}/></label>
    })}
    {test==='cmj'?<small>Her sıçramanın uçuş süresi ve tahmini yüksekliği ölçülür. Normal hızda çekilmiş kayıt kullan.</small>:
      <small>Toplam parkur · {total.toLocaleString('tr-TR')} m</small>}
  </>
}

const fmt=v=>v.toLocaleString('tr-TR',{minimumFractionDigits:2,maximumFractionDigits:3})
export function Sections({r}){
  const jump=r.test==='cmj'
  return <section className="panel directions">
    <h2>{jump?'Sıçramalar':'Parkur bölümleri'}</h2>
    <p>{r.yontem} · {jump?'Uçuş süresinden hesaplanan tahmin, aynı yükseklikte kalkış ve iniş varsayar.':'Hızlar, parkur mesafesi ve bölüm süresi üzerinden hesaplanır.'}</p>
    {jump&&r.sicramalar[r.en_iyi_tekrar-1]?.bir_kare_farki_cm!=null&&
      <p className="notice">En iyi tekrarda inişi bir kare değiştirmek yüksekliği yaklaşık {r.sicramalar[r.en_iyi_tekrar-1].bir_kare_farki_cm.toLocaleString('tr-TR',{maximumFractionDigits:1})} cm değiştirir. Geçişleri düzelt bölümünden temas karelerini kontrol et.</p>}
    {jump?<table><thead><tr><th>Tekrar</th><th>Kareler</th><th>Uçuş</th><th>Yükseklik</th></tr></thead>
    <tbody>{r.sicramalar.map(k=><tr key={k.tekrar}><th>{k.tekrar}{k.tekrar===r.en_iyi_tekrar?' ★':''}</th>
      <td>{k.ayrilma_kare}–{k.inis_kare}</td><td>{fmt(k.ucus_s)} sn</td><td>{fmt(k.yukseklik_cm)} cm</td></tr>)}</tbody></table>:
    <table><thead><tr><th>Bölüm</th><th>Mesafe</th><th>Süre</th><th>Hız</th></tr></thead>
    <tbody>{r.bolumler.map(k=><tr key={k.bolum}><th>{k.ad}<small>{k.bas_kare}–{k.bitis_kare}</small></th>
      <td>{k.mesafe_m.toLocaleString('tr-TR')} m</td><td>{fmt(k.sure_s)} sn</td><td>{fmt(k.ortalama_m_s)} m/s</td></tr>)}</tbody></table>}
  </section>
}
