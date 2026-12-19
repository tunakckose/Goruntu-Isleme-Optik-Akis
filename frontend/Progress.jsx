import React,{useState} from 'react'
import {ChartLine,ChevronDown} from 'lucide-react'

export function course(row,tests){
  if(row.test==='cmj')return 'CMJ · En iyi sıçrama'
  const route=row.rota==='uyarlama'?'5 + 5 + 10 + 10':row.rota
  const distance=row.mesafe_m?row.mesafe_m.toLocaleString('tr-TR',{maximumFractionDigits:10})+' m':'Mesafe belirtilmedi'
  const legs=row.turlar?.every(t=>t.tek_yon_m)?row.turlar.map(t=>t.tek_yon_m.toLocaleString('tr-TR')).join(' / '):null
  return [tests[row.test][0],({sag:'Sağ ayak',sol:'Sol ayak'})[row.destek_ayagi],route,distance,legs&&'Tek yön '+legs+' m'].filter(Boolean).join(' · ')
}

const date=row=>new Date(row.tarih).toLocaleString('tr-TR')
const seconds=n=>n.toLocaleString('tr-TR',{minimumFractionDigits:2,maximumFractionDigits:3})+' sn'

export default function Progress({rows,tests}){
  const [choice,select]=useState('')
  const groups=new Map()
  for(const row of rows){
    const key=JSON.stringify([row.test,row.rota,row.mesafe_m,row.destek_ayagi,row.turlar?.map(t=>[t.yon,t.tek_yon_m])])
    if(!groups.has(key))groups.set(key,[])
    groups.get(key).push(row)
  }
  const key=groups.has(choice)?choice:groups.keys().next().value
  const series=groups.get(key).map(row=>({...row,tarih:row.deneme_tarihi??row.tarih})).reverse().sort((a,b)=>a.tarih-b.tarih)
  return <section className="panel progress">
    <div className="row">
      <h2><ChartLine/>Performans gelişimi</h2>
      <span className="select"><select aria-label="Karşılaştırılacak parkur" value={key} onChange={e=>select(e.target.value)}>
        {[...groups].map(([id,items])=><option key={id} value={id}>{course(items[0],tests)} ({items.length})</option>)}
      </select><ChevronDown/></span>
    </div>
    {series[0].test!=='cmj'&&(!series[0].mesafe_m||(series[0].test==='mekik'&&!series[0].rota))&&
      <p className="notice">Parkur bilgisi eksik. Karşılaştırmadan önce mesafe ve rotanın aynı olduğunu kontrol et.</p>}
    {series.some(r=>r.kalite==='Yetersiz')&&<p className="notice">Teknik kalitesi yetersiz ölçüm var. Geçmişteki kalite filtresinden bu kayıtları çıkarabilirsin.</p>}
    <Trend key={key+series.map(r=>r.id).join()} series={series}/>
  </section>
}

function DirectionChange({before,after}){
  if(!before?.length||before.length!==after?.length)return null
  function diff(value){
    if(Math.abs(value)<.0005)return '0 sn'
    return (value>0?'+':'−')+seconds(Math.abs(value))
  }
  return <section className="directions">
    <h3>Yönlere göre süre farkı</h3>
    <p>Sonraki ölçümden önceki çıkarılır. Eksi işareti sürenin kısaldığını gösterir.</p>
    <table><thead><tr><th>Yön</th><th>Gidiş</th><th>Dönüş</th><th>Tur</th></tr></thead>
      <tbody>{after.map((t,i)=><tr key={t.yon}>
        <th>{t.yon}</th>{['gidis_s','donus_s','tur_s'].map(k=><td key={k}>{diff(t[k]-before[i][k])}</td>)}
      </tr>)}</tbody>
    </table>
  </section>
}

function Trend({series}){
  const jump=series[0].test==='cmj'
  if(jump)series=series.map(r=>({...r,sure:100*9.80665*r.sure**2/8}))
  const metric=n=>jump?n.toLocaleString('tr-TR',{minimumFractionDigits:2,maximumFractionDigits:2})+' cm':seconds(n)
  const last=series.length-1
  const [from,setFrom]=useState(Math.max(0,last-1))
  const [to,setTo]=useState(last)
  const low=series.reduce((a,b)=>Math.min(a,b.sure),Infinity)
  const best=series.reduce((a,b)=>(jump?a.sure>=b.sure:a.sure<=b.sure)?a:b)
  const max=series.reduce((a,b)=>Math.max(a,b.sure),0)
  const range=Math.max(max-low,0.01)
  const mid=(max+low)/2
  const x=i=>last?100*i/last:50
  const y=row=>50-80*(row.sure-mid)/range
  const delta=(series[from].sure-series[to].sure)*(jump?-1:1)
  const percent=Math.abs(delta)*100/series[from].sure
  function focus(i){
    if(i<=from){setFrom(i);setTo(last)}
    else setTo(i)
  }
  const picker=(label,value,change,start,end)=><label>{label}<span className="select">
    <select value={value} onChange={e=>change(Number(e.target.value))}>
      {series.map((r,i)=>i>=start&&i<=end&&<option value={i} key={r.id}>#{i+1} · {date(r)} · {metric(r.sure)} · {r.video}</option>)}
    </select><ChevronDown/>
  </span></label>
  return <>
    <div className="records">
      <div>{jump?'Son yükseklik':'Son süre'}<strong>{metric(series[last].sure)}</strong>{date(series[last])}</div>
      <div>{jump?'En yüksek':'En iyi süre'}<strong>{metric(best.sure)}</strong>{date(best)}</div>
      <div>Ortalama<strong>{metric(series.reduce((sum,r)=>sum+r.sure,0)/series.length)}</strong>{series.length} ölçüm</div>
    </div>
    {!last?<p>Gelişimi görmek için aynı parkurda bir ölçüm daha ekle.</p>:<>
      <p>{jump?'İlk analiz tarihine göre en iyi sıçrama (cm)':'İlk analiz tarihine göre süre (sn) · Daha düşük süre daha iyi performans gösterir.'}</p>
      <div className="plot">
        {[10,50,90].map(t=><div className="gridline" key={t} style={{top:t+'%'}}>
          <span>{(mid+(50-t)*range/80).toLocaleString('tr-TR',{maximumFractionDigits:3})}</span>
        </div>)}
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          <polyline fill="none" stroke="currentColor" strokeWidth="2.5" vectorEffect="non-scaling-stroke"
            points={series.map((r,i)=>x(i)+','+y(r)).join(' ')}/>
        </svg>
        {series.map((r,i)=>{
          const title='#'+(i+1)+' · '+date(r)+' · '+metric(r.sure)
          return <button key={r.id} title={title} aria-label={title} aria-pressed={i===from||i===to}
            onClick={()=>focus(i)} style={{left:x(i)+'%',top:y(r)+'%'}}/>
        })}
      </div>
      <div className="row axis"><span>#1</span><span>#{last+1}</span></div>
      <div className="compare">
        {picker('Önceki ölçüm',from,setFrom,0,to-1)}
        {picker('Sonraki ölçüm',to,setTo,from+1,last)}
      </div>
      <div className={'difference '+(delta<0?'slower':'')} role="status">
        {jump?(Math.abs(delta)<.005?'Yükseklik değişmedi':'Yükseklik '+metric(Math.abs(delta))+(delta>0?' arttı':' azaldı')):Math.abs(delta)<0.0005?'Süre değişmedi':'Süre '+seconds(Math.abs(delta))+' '+(delta>0?'kısaldı':'uzadı')+
          ' (%'+percent.toLocaleString('tr-TR',{maximumFractionDigits:2})+')'}
      </div>
      <DirectionChange before={series[from].turlar} after={series[to].turlar}/>
    </>}
  </>
}
