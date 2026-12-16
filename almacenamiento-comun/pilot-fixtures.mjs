export function pilotPdf(){
  const stream = 'BT /F1 14 Tf 50 80 Td (Prueba LDH - ESKALA) Tj ET';
  const objects = [
    '<< /Type /Catalog /Pages 2 0 R >>',
    '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 150] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
    `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`,
  ];
  let pdf = '%PDF-1.4\n';
  const offsets = [];
  for(const [index,object] of objects.entries()){
    offsets.push(pdf.length);
    pdf += `${index+1} 0 obj\n${object}\nendobj\n`;
  }
  const xref = pdf.length;
  pdf += `xref\n0 6\n0000000000 65535 f \n${offsets.map(offset=>String(offset).padStart(10,'0')+' 00000 n \n').join('')}`;
  pdf += `trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return new TextEncoder().encode(pdf).buffer;
}

export function pilotGlb(){
  const source = JSON.stringify({
    asset:{version:'2.0'},scene:0,scenes:[{nodes:[0]}],nodes:[{mesh:0}],
    meshes:[{primitives:[{attributes:{POSITION:0}}]}],
    buffers:[{byteLength:36}],bufferViews:[{buffer:0,byteLength:36,target:34962}],
    accessors:[{bufferView:0,componentType:5126,count:3,type:'VEC3',min:[0,0,0],max:[1,1,0]}],
  });
  const scene = new TextEncoder().encode(source.padEnd(Math.ceil(source.length/4)*4,' '));
  const glb = new ArrayBuffer(28+scene.length+36);
  const buffer = new DataView(glb);
  for(const [offset,value] of [[0,0x46546c67],[4,2],[8,glb.byteLength],[12,scene.length],[16,0x4e4f534a],
    [20+scene.length,36],[24+scene.length,0x004e4942]]){
    buffer.setUint32(offset,value,true);
  }
  new Uint8Array(glb).set(scene,20);
  [0,0,0,1,0,0,0,1,0].forEach((value,i)=>buffer.setFloat32(28+scene.length+i*4,value,true));
  return glb;
}
