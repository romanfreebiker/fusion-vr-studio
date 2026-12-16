// Exercise the real pointer-selection reader from both HTML viewers using a minimal
// synthetic object and DOM. Full browser layout/rendering is a separate manual test.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import {readSticker,showStickerReading} from '../../pegatinas-lectura.js';
class Element {
 constructor(tag){this.tagName=tag;this.children=[];this.style={};this.attributes={};this.handlers={};this.textContent='';}
 setAttribute(k,v){this.attributes[k]=v;}
 append(...nodes){this.children.push(...nodes);}
 addEventListener(event,handler){this.handlers[event]=handler;}
}
for(const filename of ['visor.html','visor-taller.html']){
 const source=await readFile(new URL('../../'+filename,import.meta.url),'utf8');
 test(`${filename}: selección real de lector, cambio de tipo, cierre y no selección al medir`,()=>{
  const start=source.indexOf(' // R206: decode J99');const end=source.indexOf('\n })();',start);assert.ok(start>=0&&end>start);
  const block=source.slice(start,end+'\n })();'.length);
  const document={body:new Element('body'),createElement:n=>new Element(n),createElementNS:(_,n)=>new Element(n)};
  const canvas=new Element('canvas');canvas.getBoundingClientRect=()=>({left:0,top:0,width:1280,height:720});
  const handlers={},window={addEventListener:(event,fn)=>{handlers[event]=fn}};
  let current=null;const measurement={active:false};
  const renderer={domElement:canvas,xr:{isPresenting:false}},camera={updateWorldMatrix(){}};
  const model={userData:{ldhStickerAnchor:{visible:true,updateWorldMatrix(){},traverseVisible(f){if(current)f(current)}}}};
  const THREE={Raycaster:class{setFromCamera(){}intersectObject(){return []}},Vector2:class{set(){}},Mesh:class{raycast(ray,hits){hits.push({object:this,distance:1})}}};
  vm.runInNewContext(block,{readSticker,showStickerReading,document,window,renderer,measurement,camera,model,THREE,performance});
  const [svg,card]=document.body.children,[label,value,close]=card.children;
  function select(text,color){current={isMesh:true,parent:{},userData:{name:`LDH PEGATINA | ${text} | ${color} | 100x80 | abc123`}};click();}
  function click(){const e={target:canvas,pointerId:1,button:0,clientX:50,clientY:50};handlers.pointerdown(e);handlers.pointerup(e);}
  select('↑ ESTE PILAR\\nCAMBIA\\nDE POSICION\\nA 20MM DE\\nLA CASETA','Azul');
  assert.equal(card.style.display,'block');assert.equal(card.style.backgroundColor,'#1565C0');assert.equal(value.textContent,'↑ ESTE PILAR\nCAMBIA\nDE POSICION\nA 20MM DE\nLA CASETA');assert.equal(label.textContent,'INSTRUCCIÓN DE MONTAJE');
  select('T01','Amarillo');assert.equal(value.textContent,'T01');assert.equal(card.style.backgroundColor,'#F5D342');
  click();assert.equal(card.style.display,'none');
  select('ATENCIÓN\\nNO SOLDAR','Rojo');assert.equal(card.style.backgroundColor,'#C62828');assert.equal(value.textContent,'ATENCIÓN\nNO SOLDAR');
  close.handlers.click();assert.equal(card.style.display,'none');assert.equal(svg.style.display,'none');assert.equal(value.textContent,'');
  measurement.active=true;select('ALTO','Rojo');assert.equal(card.style.display,'none');
 });
}
