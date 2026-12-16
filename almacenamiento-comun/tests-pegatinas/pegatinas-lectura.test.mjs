import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readSticker,decodeStickerText,showStickerReading} from '../../pegatinas-lectura.js';
const node=(text,color='Azul')=>({userData:{ldhSticker:true,name:`LDH PEGATINA | ${text} | ${color} | 100.000x80.000 | abcdef12 | objetivo=100x80`}});
const note='↑ ESTE PILAR\\nCAMBIA\\nDE POSICION\\nA 20MM DE\\nLA CASETA';
test('J99 blue instruction: exact lines and native matching palette',()=>{
 const s=readSticker(node(note));
 assert.equal(s.text,note.replaceAll('\\n','\n'));assert.equal(s.color,'azul');assert.equal(s.background,'#1565C0');assert.equal(s.foreground,'#FFFFFF');
 assert.equal(s.label,'INSTRUCCIÓN DE MONTAJE');
});
test('yellow old labels and red warnings keep contrast; old white and green supported',()=>{
 for(const [color,bg,fg] of [['Amarillo','#F5D342','#161616'],['Rojo','#C62828','#FFFFFF'],['Blanco','#FFFFFF','#161616'],['Verde','#64C88A','#161616']]){
  const s=readSticker(node('T01',color));assert.equal(s.text,'T01');assert.equal(s.background,bg);assert.equal(s.foreground,fg);
 }
});
test('real and serialized CRLF preserved; no JSON eval',()=>{
 assert.equal(decodeStickerText('  A\r\nB\\r\\nC\\nD\\rE\rF  '),'A\nB\nC\nD\nE\nF');
 assert.equal(readSticker(node('A\nB')).text,'A\nB');
});
test('old sanitized Three.js object name fallback',()=>{
 const s=readSticker({name:'LDH_PEGATINA_|_↑_ESTE_PILAR\\nCAMBIA_|_Azul_|_100000x80000_|_abcdef12'});
 assert.equal(s.text,'↑ ESTE PILAR\nCAMBIA');assert.equal(s.color,'azul');
 assert.equal(readSticker({name:'LDH_PEGATINA_|_RECTA_|_Amarillo_|_abcd'}).text,'RECTA');
});
test('explicit metadata and original name override sanitized name',()=>{
 const x=node('A_B | C','Azul');x.name='LDH_PEGATINA_|_other_|_Rojo_|_1x1_|_a';
 assert.equal(readSticker(x).text,'A_B | C');assert.equal(readSticker(x).color,'azul');
 x.userData.ldhStickerText='EXPLÍCITO\\nL2';x.userData.ldhStickerColor='Rojo';
 assert.equal(readSticker(x).text,'EXPLÍCITO\nL2');assert.equal(readSticker(x).color,'rojo');
});
test('non-decals and invalid explicit colors are not interpreted as CSS',()=>{
 assert.equal(readSticker({name:'ordinary mesh'}).text,'');
 assert.equal(readSticker(node('HISTÓRICA','Personalizado')).text,'HISTÓRICA');assert.equal(readSticker(node('HISTÓRICA','Personalizado')).color,'amarillo');
 const x=node('T1','Amarillo');x.userData.ldhStickerColor='url(evil)';assert.equal(readSticker(x).color,'amarillo');
});
test('selection refreshes both color and text; textContent prevents HTML injection',()=>{
 const card={style:{}},label={style:{}},value={style:{}};const ui={card,label,value};
 assert.equal(showStickerReading(ui,node(note)),true);assert.equal(card.style.backgroundColor,'#1565C0');assert.equal(value.textContent,note.replaceAll('\\n','\n'));assert.match(value.style.fontSize,/min\(/);
 assert.equal(showStickerReading(ui,node('T01','Amarillo')),true);assert.equal(card.style.backgroundColor,'#F5D342');assert.equal(value.style.fontSize,'clamp(28px,5.5vw,56px)');
 const x=node('<img src=x onerror=alert(1)>','Rojo');showStickerReading(ui,x);assert.equal(value.textContent,'<img src=x onerror=alert(1)>');assert.equal(label.textContent,'ADVERTENCIA');
});
