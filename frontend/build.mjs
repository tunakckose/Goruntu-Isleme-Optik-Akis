import {build} from 'esbuild'
import {readFile, writeFile, rename} from 'node:fs/promises'

const options = {bundle:true, write:false, minify:true, target:'es2020'}
const js = await build({...options, entryPoints:['app.jsx'],define:{'process.env.NODE_ENV':'"production"'}})
const css = await build({...options,entryPoints:['style.css'],loader:{'.woff2':'dataurl'}})
const fontLicense=await readFile('node_modules/@fontsource-variable/manrope/LICENSE','utf8')
const logo = 'data:image/png;base64,' + (await readFile('tempo.png')).toString('base64')
const icon = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="230 0 900 900"><image href="${logo}" width="1334" height="1179" clip-path="inset(0 0 29% 0)"/></svg>`
const html = `<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tempo · Saha analizi</title><link rel="icon" type="image/svg+xml" href="data:image/svg+xml,${encodeURIComponent(icon)}">
<style>${css.outputFiles[0].text}</style></head>
<body><svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><image id="tempo-logo" href="${logo}" width="1334" height="1179"/></defs></svg>
<div id="root"></div><script>${js.outputFiles[0].text.replaceAll('</script','<\\/script')}</script>
<!-- ${fontLicense} --></body></html>`
const temp='../api_deneme.html.'+process.pid+'.tmp'
await writeFile(temp,html)
await rename(temp,'../api_deneme.html')
