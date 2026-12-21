import {enter} from './login.mjs'
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true})
try {
  const p=await browser.newPage({viewport:{width:375,height:812}})
  p.on('pageerror',e=>console.error(e))
  await enter(p)
  await p.locator('.cards button').nth(3).click()
  await p.locator('.drop input').setInputFiles('../Videolar/spider-drill.mp4')
  await p.getByText(/Yön koşusu · Sporcunun/).waitFor()
  async function submit(button){
    const [response]=await Promise.all([
      p.waitForResponse(r=>r.url().endsWith('/api/analiz/spider'),{timeout:60000}),
      button.click()
    ])
    const data=await response.json()
    assert.equal(response.status(),201,JSON.stringify(data.detail))
    return data.sonuc
  }
  const r=await submit(p.getByText('Analizi başlat'))
  assert.equal(r.eksik_ilk_tur,true)
  assert.ok(Math.abs(r.toplam_s-12.58)<0.2)
  await p.locator('.directions').waitFor()
  assert.equal(await p.locator('.directions tbody tr').count(),4)
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await p.locator('.correct summary').click()
  await p.locator('.correct input').fill(String(r.bas_kare+1))
  const corrected=await submit(p.getByText('Düzeltilmiş sonucu kaydet'))
  assert.equal(corrected.bas_kare,r.bas_kare+1)
  assert.ok(corrected.toplam_s<r.toplam_s)
  assert.equal(corrected.turlar.length,4)
  console.log('Spider OK',r.olay_kareleri,corrected.toplam_s)
} finally {
  await browser.close()
}
