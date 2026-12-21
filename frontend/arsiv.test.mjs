import {enter} from './login.mjs'
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true})
try{
  const p=await browser.newPage({viewport:{width:375,height:812}})
  p.setDefaultTimeout(15000)
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  await enter(p)
  const video='../Videolar/kameradan uzaklaşan 10m sprint.mp4'
  await p.locator('.drop input').setInputFiles(video)
  await p.getByText('İki kare arasında süre ölç').click()
  await p.locator('.manual').waitFor()
  assert.equal(await p.locator('.distance input').inputValue(),'')
  await p.waitForFunction(()=>document.querySelector('.preVideo video')?.readyState>=2)
  async function mark(label,i){
    await p.locator('.preVideo video').evaluate((v,i)=>{v.currentTime=(i+.25)/24},i)
    await p.getByText(label+' olarak seç · '+i,{exact:true}).click()
  }
  await p.getByRole('button',{name:'0,25×'}).click()
  assert.equal(await p.locator('.preVideo video').evaluate(v=>v.playbackRate),.25)
  await mark('Çıkış',12)
  await mark('Bitiş',60)
  async function submit(label){
    const [r]=await Promise.all([p.waitForResponse(r=>r.url().endsWith('/api/analiz/sprint')),p.getByText(label,{exact:true}).click()])
    const data=await r.json()
    assert.equal(r.status(),201,JSON.stringify(data.detail))
    return data
  }
  const a=await submit('Analizi başlat')
  assert.equal(a.sonuc.sure_s,2)
  assert.equal(a.sonuc.ortalama_m_s,undefined)
  await p.reload()
  await p.getByText('Geçmiş',{exact:true}).click()
  await p.locator('.history').first().click()
  const attach=p.getByLabel('Özgün videoyu seç')
  await attach.setInputFiles('../Videolar/10-sprint.mp4')
  await p.getByText(/Bu video ölçümle eşleşmiyor/).waitFor()
  await attach.setInputFiles(video)
  await p.locator('.correct summary').click()
  await p.locator('.correct input').fill('13')
  const b=await submit('Düzeltilmiş sonucu kaydet')
  assert.equal(b.onceki,a.id)
  assert.deepEqual(b.sonuc.kareler,[13,60])
  await p.getByText('Önceki sürümü aç').click()
  await p.getByText('Sonraki sürümü aç').click()
  await p.getByText('Önceki sürümü aç').waitFor()
  await p.getByText('Geçmiş',{exact:true}).click()
  await p.getByText(/önceki sürüm/).first().waitFor()
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  assert.deepEqual(errors,[])
  console.log('İki kare, dosya doğrulaması ve geçmişten düzeltme geçti.')
}finally{await browser.close()}
