// R206: the saved Fusion decal name is the source of truth for J99 and older GLBs.
const palettes = Object.freeze({
  amarillo: Object.freeze({background:'#F5D342',foreground:'#161616',label:'ETIQUETA SELECCIONADA'}),
  azul: Object.freeze({background:'#1565C0',foreground:'#FFFFFF',label:'INSTRUCCIÓN DE MONTAJE'}),
  rojo: Object.freeze({background:'#C62828',foreground:'#FFFFFF',label:'ADVERTENCIA'}),
  blanco: Object.freeze({background:'#FFFFFF',foreground:'#161616',label:'PEGATINA SELECCIONADA'}),
  verde: Object.freeze({background:'#64C88A',foreground:'#161616',label:'PEGATINA SELECCIONADA'}),
});
const colorKey = value => {
  const key = typeof value === 'string' ? value.trim().toLowerCase() : '';
  return Object.hasOwn(palettes,key) ? key : '';
};

// J99 encodes line breaks as literal backslash-n in the native decal name.
// Real line breaks and legacy names are accepted too; the displayed value is text only.
export function decodeStickerText(value){
  return typeof value === 'string' ? value.replace(/\\r\\n|\\n|\\r|\r\n?/g,'\n').trim() : '';
}

function parseName(value,sanitized=false){
  if(typeof value !== 'string')return null;
  const parts=value.split('|');
  if(!/^LDH[ _]+PEGATINA[ _]*$/i.test(parts[0]||'')||parts.length<3)return null;
  const unwrap=s=>sanitized?s.replace(/^[_\s]+|[_\s]+$/g,''):s.trim();
  // Match a known palette followed by the recorded decal dimensions. Scan
  // from the end so vertical bars in text cannot be mistaken for metadata.
  let colorIndex=-1;
  for(let i=parts.length-2;i>=2;i--){
    if(colorKey(unwrap(parts[i]))&&/^[\d.,]+x[\d.,]+$/i.test(unwrap(parts[i+1]))){colorIndex=i;break;}
  }
  // Compatibility with old exported names without dimensions.
  if(colorIndex<0 && parts.length>=3 && colorKey(unwrap(parts[2])))colorIndex=2;
  // Older exports might carry a custom color; preserve text with safe yellow fallback.
  if(colorIndex<0){for(let i=parts.length-2;i>=2;i--){if(unwrap(parts[i])&&/^[\d.,]+x[\d.,]+$/i.test(unwrap(parts[i+1]))){colorIndex=i;break;}}}
  if(colorIndex<0 && parts.length>=4 && unwrap(parts[2]))colorIndex=2;
  if(colorIndex<0)return null;
  let text=unwrap(parts.slice(1,colorIndex).join('|'));
  if(sanitized)text=text.replace(/_/g,' ');
  return {text:decodeStickerText(text),color:colorKey(unwrap(parts[colorIndex]))};
}

export function readSticker(object){
  const meta=object?.userData||{};
  // GLTFLoader preserves the original, unsanitized node name in userData.name.
  const named=parseName(meta.name)||parseName(object?.name,true);
  const text=decodeStickerText(meta.ldhStickerText)||named?.text||'';
  const color=colorKey(meta.ldhStickerColor)||named?.color||'amarillo';
  return {text,color,...palettes[color]};
}

export function showStickerReading({card,label,value},object){
  const reading=readSticker(object);
  if(!reading.text)return false;
  card.style.backgroundColor=reading.background;
  card.style.color=reading.foreground;
  label.style.color=reading.foreground;
  label.textContent=reading.label;
  value.textContent=reading.text;
  const lines=reading.text.split('\n').length;
  // Retain the original large single-line text. On multi-line instructions
  // prefer showing the whole note; very long ones may still scroll.
  value.style.fontSize=lines===1?'clamp(28px,5.5vw,56px)':`clamp(20px,min(5.5vw,${Math.max(2.4,29/lines)}vh),56px)`;
  card.style.display='block';
  return true;
}
