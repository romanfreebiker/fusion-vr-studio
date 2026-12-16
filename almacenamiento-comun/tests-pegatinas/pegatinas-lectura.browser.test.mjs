// Test the actual selected-sticker reader block from both viewers in Chromium.
// A synthetic ray hit stands in for a loaded GLB, so no work model is exposed.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {once} from 'node:events';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require('playwright');
const moduleText=await readFile(new URL('../../pegatinas-lectura.js',import.meta.url),'utf8');
const note='↑ ESTE PILAR\\nCAMBIA\\nDE POSICION\\nA 20MM DE\\nLA CASETA';
const expected=note.replaceAll('\\n','\n');
for(const filename of ['visor.html','visor-taller.html']){
 const source=await readFile(new URL('../../'+filename,import.meta.url),'utf8');
 const start=source.indexOf(' // R206: decode J99');const end=source.indexOf('\n })();',start);
 assert.ok(start>=0&&end>start,'No se localizó el lector');
 const block=source.slice(start,end+'\n })();'.length);
 const html=`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>html,body{margin:0}canvas{display:block;width:100vw;height:100vh;background:#94b1ca}</style><canvas></canvas><script type="module">
 import {readSticker,showStickerReading} from '/pegatinas-lectura.js';
 let current=null;
 window.setSyntheticSticker=(name)=>{current={isMesh:true,parent:{},userData:{name}}};
 const renderer={domElement:document.querySelector('canvas'),xr:{isPresenting:false}},measurement={active:false},camera={updateWorldMatrix(){}};
 const model={userData:{ldhStickerAnchor:{visible:true,updateWorldMatrix(){},traverseVisible(f){if(current)f(current)}}}};
 const THREE={Raycaster:class{setFromCamera(){}intersectObject(){return []}},Vector2:class{set(){}},Mesh:class{raycast(ray,hits){hits.push({object:this,distance:1})}}};
 ${block}
 window.readerReady=true;</script>`;
 test(`${filename}: selección PC/móvil, saltos, color, contraste y cierre`,async()=>{
  const server=createServer((req,res)=>{const mod=req.url.startsWith('/pegatinas-lectura.js');res.writeHead(200,{'Content-Type':mod?'text/javascript; charset=utf-8':'text/html; charset=utf-8'});res.end(mod?moduleText:html);});
  server.listen(0,'127.0.0.1');await once(server,'listening');
  let browser;
  try{
   browser=await chromium.launch({...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),headless:true,args:['--no-sandbox']});
   for(const size of [{width:1280,height:720},{width:390,height:844}]){
    const page=await browser.newPage({viewport:size,hasTouch:size.width<500,isMobile:size.width<500});
    const errors=[];page.on('pageerror',err=>errors.push(err.message));
    await page.goto(`http://127.0.0.1:${server.address().port}/`);await page.waitForFunction(()=>window.readerReady);
    async function select(text,color){await page.evaluate(name=>window.setSyntheticSticker(name),`LDH PEGATINA | ${text} | ${color} | 100.000x80.000 | abcdef12`);if(size.width<500)await page.touchscreen.tap(50,50);else await page.mouse.click(50,50);}
    await select(note,'Azul');const card=page.getByRole('region',{name:'Pegatina seleccionada'});await card.waitFor({state:'visible'});
    const view=card.getByRole('status');assert.equal(await view.textContent(),expected);
    const {background,color,overflow,rect,whiteSpace,fontSize}=await card.evaluate(el=>({background:getComputedStyle(el).backgroundColor,color:getComputedStyle(el).color,overflow:el.scrollHeight-el.clientHeight,rect:el.getBoundingClientRect().toJSON(),whiteSpace:getComputedStyle(el.querySelector('[role=status]')).whiteSpace,fontSize:getComputedStyle(el.querySelector('[role=status]')).fontSize}));
    assert.equal(background,'rgb(21, 101, 192)');assert.equal(color,'rgb(255, 255, 255)');assert.equal(whiteSpace,'pre-wrap');assert.ok(overflow<=1,`texto no cabe en ${filename} ${size.width}: ${overflow}`);assert.ok(rect.left>=0&&rect.right<=size.width&&rect.bottom<=size.height);assert.ok(parseFloat(fontSize)>=20);
    await select('T01','Amarillo');assert.equal(await view.textContent(),'T01');assert.equal(await card.evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(245, 211, 66)');
    await select('ATENCIÓN\\nNO SOLDAR','Rojo');assert.equal(await view.textContent(),'ATENCIÓN\nNO SOLDAR');assert.equal(await card.evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(198, 40, 40)');
    await card.getByRole('button',{name:'Cerrar lectura de pegatina'}).click();await card.waitFor({state:'hidden'});
    assert.deepEqual(errors,[]);await page.close();
   }
  }finally{if(browser)await browser.close();await new Promise(r=>server.close(r));}
 });
}
