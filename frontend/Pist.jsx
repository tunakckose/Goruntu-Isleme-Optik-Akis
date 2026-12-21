import {PlaybackRate} from './Check'
import React,{useRef,useState} from 'react'

// Köşegenlerin kesişiminden, enine çizgilerin kaçış noktasına giden doğru.
function middle(points){
  const cross=([a,b,c],[x,y,z])=>[b*z-c*y,c*x-a*z,a*y-b*x]
  const [a,b,c,d]=points.map(([x,y])=>[x,y,1])
  const line=cross(cross(cross(a,d),cross(b,c)),cross(cross(a,b),cross(c,d)))
  return [cross(a,c),cross(b,d)].map(edge=>{
    const [x,y,z]=cross(edge,line)
    return [x/z,y/z]
  })
}

// Paralel kulvar kenarlarının kaçış noktasını kullanarak enine oranı görüntüye taşı.
function lane(points,t){
  const [[x,y],[u,v],[a,b],[c,d]]=points
  const den=(u-x)*(d-b)-(v-y)*(c-a)
  const num=(a-x)*(d-b)-(b-y)*(c-a)
  const k=den===0?t:t*num/(num+(t-1)*den)
  return [x+k*(u-x),y+k*(v-y)]
}

const labels=['Çıkış','Orta','Bitiş']
export default function Pist({url,name,detected,info,onError,track,setTrack}){
  const video=useRef()
  const [size,resize]=useState(null)
  const drag=useRef(null)
  const [playing,play]=useState(false)
  const suggested=info.dubalar||[]
  const points=track?.points??suggested
  const paired=track?.paired??(suggested.length===4)
  const ratio=track?.ratio??.5
  function change(next){
    setTrack({points,paired,ratio,auto,...next})
    setEvents([])
  }
  const [fps,setFps]=useState(String(detected||'')),[frame,setFrame]=useState(0)
  const [events,setEvents]=useState([]),[waiting,wait]=useState(false)
  const [failed,fail]=useState(false)
  const auto=track?.auto??paired
  const last=size&&fps>0?Math.max(0,Math.round(size.duration*fps)-1):0
  const mid=points.length===4?middle(points):[]
  const axis=paired&&points.length===4?[lane(points,ratio),lane([...points.slice(2),...points.slice(0,2)],ratio)]:[]
  const valid=mid.length===2&&[...mid,...axis].flat().every(Number.isFinite)
  function seek(i,rate=+fps){
    if(!size)return
    video.current.pause()
    setFrame(i)
    video.current.currentTime=rate>0?(i+.25)/rate:0
    wait(video.current.seeking)
  }
  function xy(e){
    const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(e.currentTarget.getScreenCTM().inverse())
    return [Math.max(0,Math.min(size.w-1,Math.round(p.x))),Math.max(0,Math.min(size.h-1,Math.round(p.y)))]
  }
  function start(e){
    if(waiting||!e.isPrimary)return
    video.current.pause()
    const p=xy(e)
    const distances=points.map(([x,y])=>Math.hypot(x-p[0],y-p[1]))
    const nearest=Math.min(...distances)
    const index=nearest<=size.w*.022?distances.indexOf(nearest):points.length
    if(index>=4)return
    drag.current=index
    e.currentTarget.setPointerCapture(e.pointerId)
    if(index===points.length)change({points:[...points,p]})
  }
  function move(e){
    if(drag.current===null||!e.isPrimary)return
    const p=xy(e)
    change({points:points.map((old,i)=>i===drag.current?p:old)})
  }
  return <div className="pist">
    <p>{name}</p>
    {suggested.length===4&&<strong>İki duba çifti algılandı</strong>}
    <label className="confirm"><input type="checkbox" checked={paired} onChange={e=>change({paired:e.target.checked,auto:e.target.checked})}/>Yandan çekim · Çift duba</label>
    {paired?<p>Turuncu çıkış, pembe bitiş, yeşil yarı mesafe. Önce çıkıştaki uzak ve yakın dubayı, sonra bitişteki uzak ve yakın dubayı kontrol et. Uçları tabanlara sürükle.</p>:<p>Önce çıkış çizgisinin iki ucuna, sonra bitiş çizgisinin aynı sıradaki uçlarına dokun. Aynı kulvarın kenarlarını kullan. Yeşil çizgi yarı mesafeyi gösterir. Noktaları sürükleyebilirsin.</p>}
    <div className="pistFrame">
      <video ref={video} src={url||undefined} muted playsInline preload="auto"
        onPlay={()=>play(true)} onPause={()=>play(false)}
        onTimeUpdate={e=>{if(!e.target.seeking&&fps>0)setFrame(Math.min(last,Math.floor(e.target.currentTime*fps+.0001)))}}
        onError={onError} onSeeked={()=>wait(false)}
        onLoadedMetadata={({target:v})=>{
          if(!Number.isFinite(v.duration)||!v.videoWidth){fail(true);return}
          resize({w:info.w||v.videoWidth,h:info.h||v.videoHeight,duration:v.duration})
        }}/>
      {size&&<svg viewBox={'0 0 '+size.w+' '+size.h} onPointerDown={start} onPointerMove={move}
        onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null} aria-label="Pist noktaları">
        {[points.slice(0,2),points.slice(2),valid?mid:[]].map((pair,i)=>pair.length===2&&
          <line key={i} x1={pair[0][0]} y1={pair[0][1]} x2={pair[1][0]} y2={pair[1][1]}
            stroke={i===2?'#77ff90':i===1?'#ff6198':'#ffce44'} strokeWidth="3" vectorEffect="non-scaling-stroke"/>)}
        {valid&&paired&&<line x1={axis[0][0]} y1={axis[0][1]} x2={axis[1][0]} y2={axis[1][1]} stroke="#64eaff" strokeDasharray="6 4" strokeWidth="2" vectorEffect="non-scaling-stroke"/>}
        {points.map(([x,y],i)=><circle key={i} cx={x} cy={y} r={size.w*.009} fill={i<2?'#ffce44':'#ff6198'} stroke="black" vectorEffect="non-scaling-stroke"/>)}
      </svg>}
    </div>
    {failed&&<p role="alert">Video önizlenemiyor. Sabit kare hızlı bir MP4 seç.</p>}
    <div className="row"><b>{points.length}/4 nokta</b>
      <button className="link" type="button" disabled={!points.length} onClick={()=>change({points:points.slice(0,-1)})}>Son noktayı sil</button></div>
    <div className="row">
      {points.length===4&&<button className="link" type="button" onClick={()=>change({points:[...points.slice(2),...points.slice(0,2)]})}>Çıkış ve bitişi değiştir</button>}
      {!!suggested.length&&<button className="link" type="button" onClick={()=>change({points:suggested,ratio:.5,paired:true,auto:true})}>Algılanana dön</button>}
    </div>
    {paired&&<label>Koşu hattı · Uzak dubadan %{Math.round(ratio*100)}
      <input name="kosu_hatti" type="range" min="0" max="1" step=".01" value={ratio} onChange={e=>change({ratio:+e.target.value})}/>
      <small>Mavi kesikli hattı sporcunun koştuğu yere getir. Sporcu bu hattı izliyorsa kutu merkezinin zemindeki izdüşümü geçişi belirler.</small>
    </label>}
    {points.length===4&&!valid&&<p role="alert">Çizgiler belirlenemedi. Nokta sırasını kontrol et.</p>}
    {detected&&<p>Dosyadan okunan hız · {+detected.toFixed(3)} FPS</p>}
    <label>Dosya FPS değeri<input name="pist_fps" type="number" min="0.01" step="any" required value={fps}
      onChange={e=>{setFps(e.target.value);setEvents([]);seek(0,+e.target.value)}}/></label>
    <label className="confirm"><input type="checkbox" name="pist_otomatik" value="true" checked={auto}
      onChange={e=>change({auto:e.target.checked})}/>Geçişleri otomatik bul</label>
    <p>{auto&&paired?'Çizgileri koşu yönünde doğrula. Kamera sabit, sporcu çıkıştan önce ve bitişten sonra görünür olmalı.':auto?'Hafif kamera titreşimleri otomatik düzeltilir. Kulvar dışında sabit ayrıntılar görünsün. Sporcuyu çıkıştan önce ve bitişten sonra kadrajda tut. Takip kutusunun alt orta noktası kullanılır.':'Kaydırıcıyla kareyi bul, ardından Çıkış, Orta ve Bitiş düğmelerini sırayla kullan. Her çizgide aynı geçiş ölçütünü uygula. Sonuçtaki kontrol karelerini doğrula.'}</p>
    <button type="button" className="link" disabled={!size} onClick={()=>playing?video.current.pause():video.current.play()}>{playing?'Duraklat':'Videoyu oynat'}</button>
    <PlaybackRate video={video}/>
    <input aria-label="Kare seç" type="range" min="0" max={last} value={frame} onChange={e=>seek(+e.target.value)}/>
    <div className="row">
      <button type="button" className="link" disabled={!frame} onClick={()=>seek(frame-1)}>−1 kare</button>
      <b>{frame} / {last}</b>
      <button type="button" className="link" disabled={frame>=last} onClick={()=>seek(frame+1)}>+1 kare</button>
    </div>
    {!auto&&<div className="pistEvents">{labels.map((label,i)=><button type="button" key={label}
      disabled={!valid||!last||waiting||playing||events.length<i||(i>0&&events[i-1]>=frame)}
      onClick={()=>setEvents([...events.slice(0,i),frame])}>{label} · {events[i]??'Seç'}</button>)}</div>}
    <input type="hidden" name="pist" value={points.flat().join(' ')}/>
    {!auto&&<input type="hidden" name="kareler" value={events.join(' ')}/>}
  </div>
}
