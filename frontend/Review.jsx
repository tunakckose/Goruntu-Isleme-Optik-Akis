import {Steps,useFrame,Correct} from './Check'
import React,{useEffect,useRef,useState} from 'react'

const coords=s=>s?.trim()?s.trim().split(/\s+/).map(Number):[]
const pairs=a=>Array.from({length:Math.floor(a.length/2)},(_,i)=>a.slice(i*2,i*2+2))
const dot=([x,y],i)=><circle key={i} cx={x} cy={y} r="6" fill="#ffe655" stroke="#142d28" strokeWidth="2" vectorEffect="non-scaling-stroke"/>
const rect=([x,y,w,h])=><rect x={x} y={y} width={w} height={h} fill="#64ffae20" stroke="#4affab" strokeWidth="2" vectorEffect="non-scaling-stroke"/>

export function Mark({url,test,opts,update,info,onError}){
  const [size,resize]=useState(null),[mode,set]=useState(''),[start,first]=useState(null)
  const cones=pairs(coords(opts.koniler)), box=coords(opts.kutu)
  const steps=test==='505'?['Kırmızı geçiş','Sarı dönüş']:test==='mekik'?['İlk uç','Orta','Diğer uç']:['Çıkış','Orta','Bitiş']
  function save(key,value){update(o=>({...o,[key]:value.join(' ')}))}
  function add(e){
    const b=e.currentTarget.getBoundingClientRect()
    const [x,y]=[Math.floor((e.clientX-b.left)*size.w/b.width),Math.floor((e.clientY-b.top)*size.h/b.height)]
    if(mode==='koniler'){
      if(cones.length<steps.length)save(mode,[...cones.flat(),x,y])
    }else if(!start)first([x,y])
    else{
      const w=Math.abs(start[0]-x),h=Math.abs(start[1]-y)
      if(Math.min(w,h)>=10)save(mode,[Math.min(start[0],x),Math.min(start[1],y),w,h])
      first(null)
    }
  }
  return <div className="mark">
    <div className="row">{[['koniler','Koni seç'],['kutu','Sporcu seç']].map(([key,name])=>
      <button key={key} type="button" className="link" aria-pressed={mode===key} onClick={()=>{set(mode===key?'':key);first(null)}}>{name}</button>)}</div>
    {mode&&<>
      {test==='505'&&mode==='kutu'&&<p>505 için kutuyu yalnızca yandan veya uzaklaşırken kullan.</p>}
      <p>{mode==='koniler'?steps[cones.length]?'Koni tabanına dokun · '+steps[cones.length]:'Koniler seçildi':'İlk karede sporcunun etrafındaki kutunun iki karşı köşesine dokun. En az 10 × 10 piksel.'}</p>
      <div className="pistFrame"><video muted playsInline preload="auto" src={url||undefined}
        onError={onError} onLoadedMetadata={({target:v})=>resize({w:info?.w||v.videoWidth,h:info?.h||v.videoHeight})}/>
        {size&&<svg aria-label="Görüntüden seçim" viewBox={'0 0 '+size.w+' '+size.h} onClick={add}>
          {cones.map(dot)}{box.length===4&&rect(box)}{start&&dot(start,'start')}
        </svg>}
      </div>
      <div className="row"><button type="button" className="link" onClick={()=>{save(mode,[]);first(null)}}>Seçimi temizle</button>
      <button type="button" className="link" onClick={()=>set('')}>Tamam</button></div>
    </>}
    {(cones.length>0||box.length>0)&&<p>{cones.length} koni · {box.length?'Sporcu kutusu seçildi':'Otomatik takip'}</p>}
  </div>
}

export function Replay({play,r,src,busy,correct}){
  const [data,load]=useState(null)
  const {url,onError}=play
  const [failed,fail]=useState(false),[visible,show]=useState(true)
  const video=useRef()
  useEffect(()=>{
    fetch(src).then(res=>res.json()).then(load).catch(()=>fail(true))
  },[src])
  const index=useFrame(video,data?.t,url)
  const cones=r.koniler||(r.kapi?[r.kapi,r.donus]:[])
  const lines=r.pist_cizgileri||cones.map(([x,y])=>r.aci==='yan'?[[x,0],[x,data?.h]]:[[0,y],[data?.w,y]])
  const axis=r.kosu_hatti
  const tour=r.spider_mod==='yon'&&r.turlar.find(k=>index>=k.bas_kare&&index<=k.merkez_kare)
  function ground(a){
    if(!a||a.length!==4)return a
    const x=a[0]+a[2]/2
    if(!axis)return [x,a[1]+a[3]]
    const [[x1,y1],,[x2,y2]]=axis
    return [x,y1+(x-x1)*(y2-y1)/(x2-x1)]
  }
  const b=data?.iz[index]
  const step=data?.poz_adim||1
  const pose=data?.eklemler?.[Math.floor(index/step)*step]
  const bones=[[11,12],[11,13],[13,15],[12,14],[14,16],[11,23],[12,24],[23,24],[23,25],[25,27],[27,31],[24,26],[26,28],[28,32]]
  const trail=data?.iz.slice(Math.max(0,index-20),index+1).map(ground)
  return <section className="panel replay">
    <div className="row"><h2>Takip videosu</h2>
      {document.fullscreenEnabled&&<button type="button" className="link" onClick={()=>video.current?.parentElement.requestFullscreen().catch(()=>{})}>Tam ekran</button>}<label className="confirm"><input type="checkbox" checked={visible} onChange={e=>show(e.target.checked)}/>İşaretler</label></div>
    {failed?<p role="alert">Önizleme açılamadı. Kontrol karelerini inceleyin.</p>:
    <div className="pistFrame"><video controls playsInline ref={video} src={url||undefined} onError={onError}/>
      {visible&&data&&<svg viewBox={'0 0 '+data.w+' '+data.h}>
        <g transform={data.matrisler?.[index]?'matrix('+data.matrisler[index].join(' ')+')':undefined}>
        {lines.map(([[x,y],[u,v]],i)=><line key={i} x1={x} y1={y} x2={u} y2={v} stroke={axis?['#ffce44','#77ff90','#ff6198'][i]:'#ffd534'} strokeWidth="2" vectorEffect="non-scaling-stroke"/>)}
        {axis&&<line x1={axis[0][0]} y1={axis[0][1]} x2={axis[2][0]} y2={axis[2][1]} stroke="#64eaff" strokeDasharray="6 4" strokeWidth="2" vectorEffect="non-scaling-stroke"/>}
        {axis&&b&&<circle cx={ground(b)[0]} cy={ground(b)[1]} r={data.w*.006} fill="#fff" stroke="#036955" vectorEffect="non-scaling-stroke"/>}
        {r.isaretler?.map(dot)}{cones.map(dot)}{data.nesneler[index]?.map(dot)}
        {trail.map((a,i)=>a&&trail[i-1]&&<line key={i} x1={trail[i-1][0]} y1={trail[i-1][1]} x2={a[0]} y2={a[1]} stroke="#46ffc7" strokeWidth="3" vectorEffect="non-scaling-stroke"/>)}
        {b&&(b.length===4?rect(b):dot(b,'foot'))}
        </g>
        {pose&&bones.map(([a,b])=>pose[a]&&pose[b]&&<line key={a+'-'+b}
          x1={pose[a][0]*data.w} y1={pose[a][1]*data.h} x2={pose[b][0]*data.w} y2={pose[b][1]*data.h}
          stroke="#0cf" strokeWidth="3" vectorEffect="non-scaling-stroke"/>)}
      </svg>}
    </div>}
    {data&&!failed&&<>
      <Steps video={video} index={index} t={data.t}/>
      <Correct {...{video,index,r,correct,busy}} t={data.t}/>
    </>}
    <p>Kare {index} · {r.salon?r.yontem:r.iki_kare?'Seçilen aralık · '+r.kareler.join(' – '):axis?'Turuncu çıkış, pembe bitiş, yeşil yarı mesafe. Mavi hat uzak dubadan %'+Math.round(r.hat_orani*100)+'.':r.spider_mod==='yon'?(tour?tour.yon+' · '+(index<tour.hedef_kare?'Hedefe gidiş':'Merkeze dönüş'):'Tam tur dışında'):r.test==='spider'?'Algılanan koniler':'Sarı çizgiler geçiş hizalarını gösterir.'} Bu önizleme yalnızca yüklediğin video açıkken kullanılabilir.</p>
  </section>
}
