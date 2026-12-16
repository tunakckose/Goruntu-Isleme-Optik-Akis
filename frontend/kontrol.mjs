import { chromium } from 'playwright-core'
import {mkdir} from 'node:fs/promises'
import assert from 'node:assert/strict'

await mkdir('.kontrol',{recursive:true})
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,
  args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']})
try{
  const p=await browser.newPage({viewport:{width:1366,height:900}})
  p.on('pageerror',e=>console.log('Hata',e.message))
  await p.goto('http://127.0.0.1:8000/')
  await p.getByText('Sistem hazır').waitFor({timeout:5000})
  await p.evaluate(()=>document.fonts.ready)
  await p.screenshot({path:'.kontrol/masa.png',fullPage:true})
  await p.setViewportSize({width:375,height:812})
  await p.screenshot({path:'.kontrol/mobil.png',fullPage:true})
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  for(const i of [1,2,3,0])await p.locator('.cards button').nth(i).click()
  await p.locator('.guide').click()
  await p.keyboard.press('Escape')
  await p.getByRole('button',{name:'Kamera',exact:true}).click()
  await p.getByText('Kaydı başlat').click({timeout:6000})
  await p.waitForTimeout(2100)
  await p.getByText('Kaydı bitir').click()
  await p.locator('.filename').waitFor({timeout:5000})
  const download=await Promise.all([p.waitForEvent('download'),p.locator('.filename a').click()])
  console.log(download[0].suggestedFilename())
  await download[0].saveAs('.kontrol/'+download[0].suggestedFilename())
  await p.getByText('Kaldır').click()
  await p.setViewportSize({width:1366,height:900})
  await p.locator('.drop input').setInputFiles('../Videolar/10-sprint.mp4')
  await p.getByText('Analizi başlat').click()
  await p.getByText('Sprint sonucu').waitFor({timeout:90000})
  await p.locator('.gallery img').evaluate(img=>img.decode())
  await p.screenshot({path:'.kontrol/sonuc.png',fullPage:true})
  await p.getByText('Geçmiş',{exact:true}).click()
  await p.locator('.history').first().click()
  await p.getByText('Sprint sonucu').waitFor()
  if(process.env.TUM_TESTLER){
    for(const [index,name,video,count] of [[1,'505','505.sağ ve sol destek',2],[2,'Mekik','5-10-5 mekik',4],[3,'Tenis Spider','Tenis Spider Testi',5]]){
      await p.getByText('Yeni analiz',{exact:true}).click()
      await p.locator('.cards button').nth(index).click()
      await p.getByText('Kaldır').click()
      await p.locator('.drop input').setInputFiles('../Videolar/'+video+'.mp4')
      await p.getByText('Analizi başlat').click()
      await p.getByText(name+' sonucu').waitFor({timeout:90000})
      assert.equal(await p.locator('.bar').count(),count)
      const [report]=await Promise.all([p.waitForEvent('download'),p.locator('a.report[href$=".csv"]').first().click()])
      assert.equal(await report.failure(),null)
      console.log(name,await p.locator('.stats strong').first().innerText(),report.suggestedFilename())
    }
  }
  console.log('Tarayıcı testi geçti.')
}finally{await browser.close()}
