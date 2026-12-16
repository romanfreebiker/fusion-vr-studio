"""Generate J101 from exact tested J100, preserving all other tools."""
from pathlib import Path
from hashlib import sha256
import argparse

J100_HASH = 'f53ac886f67bd94fe7597eed0e255c1f100c34318e4983a3ff21b9987f2b0133'

def build(base):
    raw=Path(base).read_bytes()
    if sha256(raw).hexdigest()!=J100_HASH:raise ValueError('El respaldo J100 no coincide')
    source=raw.decode('utf-8')
    def patch(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError('Punto de integración ambiguo: '+old[:100])
        source=source.replace(old,new,1)
    def replace_method(name,following,new):
        nonlocal source
        start=source.index('    def '+name+'(',source.index('class Review:'))
        end=source.index('    def '+following+'(',start+1)
        source=source[:start]+new.rstrip()+'\n'+source[end:]
    patch("VERSION = 'V32-J100'  # Candidato local, no producción","VERSION = 'V32-J101'  # Candidato local, no producción")
    patch("        self.habitual_rows={}\n        prefabricated=[]","        self.habitual_rows={}\n        self.row_labels={}\n        prefabricated=[]")
    patch("        self.confirm=envio.children.addBoolValueInput('confirm_review','He revisado medidas, omisiones y piezas especiales',True,'',False)","        self.confirm=envio.children.addBoolValueInput('confirm_review','He revisado medidas, omisiones y piezas especiales',True,'',False)\n        self.omission_status=envio.children.addTextBoxCommandInput('omission_status','Omisiones','',4,True)\n        self.omission_status.isFullWidth=True")
    patch("        review_heading(envio.children,'common_pilot_info','Prueba de almacenamiento común','Receta + planos vinculados + 3D opcional. No guarda nada en la nube; el envío habitual sigue intacto.')","        review_heading(envio.children,'common_pilot_info','Prueba de almacenamiento común','Para probar con o sin 3D, pulsa Probar envío completo (local). Enviar a LDH (solo receta) abre Configuración habitual, sin planos ni 3D. La prueba no guarda conceptos en la nube.')")
    patch("        command.okButtonText='Enviar a LDH'","        command.okButtonText='Enviar a LDH (solo receta)'")
    patch("    def add_row(self,inputs,label,total,exact,options,info_override=None,prefabricated=None,habitual_key=None):\n        if total:","    def add_row(self,inputs,label,total,exact,options,info_override=None,prefabricated=None,habitual_key=None):\n        self.row_labels[str(len(self.rows))]=label\n        if total:")
    patch("info='Espesor: '+number_text(prefabricated['thickness_mm'])+' mm. Elige la ficha completa o indica 0 unidades para omitir.'","info='Espesor: '+number_text(prefabricated['thickness_mm'])+' mm. Elige la ficha o deja Sin vincular / omitir. No es necesario cambiar las unidades.'")
    replace_method('refresh_overview','assignment_key','''    def refresh_overview(self):
        counts=Counter()
        omissions=[]
        for i,(dd,quantity,options,total) in enumerate(self.rows):
            idx=str(i)
            unit='ud' if idx in self.prefabricated_rows else 'mm'
            label=self.row_labels.get(idx,'Fila '+str(i+1))
            try: value=Decimal(quantity.value.strip().replace(',','.'))
            except InvalidOperation: value=Decimal('NaN')
            if not value.is_finite() or value<0 or (unit=='ud' and value not in (0,1)):
                counts['por revisar']+=1
                continue
            try:
                alternate,_=self.split_values(idx)
                if alternate and (alternate>value+Decimal('0.05') or abs(value-Decimal(str(total)))>Decimal('0.005')):
                    raise ValueError('Reparto no válido.')
            except ValueError:
                counts['por revisar']+=1
                continue
            if value==0:
                if total:
                    counts['omisiones']+=1
                    omissions.append(label+' · '+number_text(total)+' '+unit)
                continue
            index=dd.selectedItem.index
            linked=0<index<=len(options)
            manual=index==len(options)+1 and bool(self.manual_names[idx].value.strip())
            if linked or manual or (alternate and alternate>=value-Decimal('0.05')):
                counts['con material']+=1
            elif index!=0:
                counts['por revisar']+=1
            if index==0 and value-alternate>0 and (not alternate or value-alternate>Decimal('0.05')):
                counts['omisiones']+=1
                omissions.append(label+' · '+number_text(value-alternate)+' '+unit)
                if alternate: counts['con material']+=1
        status=' · '.join(f'{counts[label]} {label}' for label in ('con material','omisiones','por revisar') if counts[label])
        self.overview.formattedText='<b>Despiece de materiales · LDHconnect '+VERSION+'</b><br />'+(status or 'Sin materiales lineales ni prefabricados por enviar.')
        self.omission_status.isVisible=bool(omissions)
        self.omission_status.text=('NO SE ENVIARÁN A LA RECETA (se conservan las medidas y el diseño):\\n'+'\\n'.join(omissions)+'\\nRevisa y confirma las omisiones antes de enviar.') if omissions else ''
''')
    patch("        return {'manual':manual.value} if i==len(options)+1 else {'id':options[i-1]['id']} if i else {}","        return {'manual':manual.value} if i==len(options)+1 else {'id':options[i-1]['id'],'catalog_key':list(catalog_key(options[i-1]))} if i else {'omit':True}")
    patch("    def restore_selection(self,dd,options,manual,record):\n        if 'manual' in record:","    def restore_selection(self,dd,options,manual,record):\n        if record.get('omit') is True:\n            dd.listItems.item(0).isSelected=True; manual.isVisible=False\n            return True\n        if 'manual' in record:")
    patch("        design=adsk.fusion.Design.cast(self.app.activeProduct)\n        saved={}\n        for i,(dd,mm,options,total) in enumerate(self.rows):","        design=adsk.fusion.Design.cast(self.app.activeProduct)\n        attr=design.rootComponent.attributes.itemByName('LDHconnect','material_assignments_v22')\n        saved=json.loads(attr.value) if attr else {}\n        if not isinstance(saved,dict):raise ValueError('Asignaciones existentes no válidas.')\n        for i,(dd,mm,options,total) in enumerate(self.rows):")
    patch("                if not value.is_finite() or value not in (0,1): raise ValueError('Indica 1 unidad para vincular la pieza o 0 para omitirla.')\n                if value:\n                    material=self.selected_material(str(i))\n                    if not material and not require_confirm: continue\n                    if not material: raise ValueError('Selecciona el prefabricado de Stock para '+self.prefabricated_rows[str(i)]['body']+' o indica 0 para omitirlo.')\n                    prefabricated.append((material,1))","                if not value.is_finite() or value not in (0,1): raise ValueError('La cantidad del prefabricado debe ser 0 o 1.')\n                if value:\n                    material=self.selected_material(str(i))\n                    if material is not None:prefabricated.append((material,1))")
    patch("            if material is None:\n                if total: raise ValueError('Vincula cada candidato o pon 0 mm para descartarlo.')\n                continue","            if material is None:\n                # Explicitly unlinked rows are excluded without zeroing detected lengths.\n                continue")
    # Keep compound integrity/ownership strict; only explicitly omitted rows/traces
    # are covered without material. An empty model still fails concept_payload.
    patch("                name=self.prefabricated_rows[idx]['body']; material=self.selected_material(idx)\n                if value!=1 or not material or name not in owner: raise ValueError('Vincula el prefabricado por modelo: '+name)\n                b=buckets[owner[name]]; b['units'].append((material,1)); b['seen'].add(name); continue","                name=self.prefabricated_rows[idx]['body']; material=self.selected_material(idx) if value else None\n                if value not in (0,1) or name not in owner: raise ValueError('Prefabricado sin cantidad o procedencia válida: '+name)\n                b=buckets[owner[name]]\n                if material is not None:b['units'].append((material,1))\n                b['seen'].add(name); continue")
    patch("Envio compuesto: no se pueden repartir totales manuales, omitidos o modificados. Restablece el despiece geometrico de la fila ","Envio compuesto: conserva el total geométrico de cada fila. Para omitir, deja Sin vincular / omitir. Restablece la fila ")
    patch("                if not material: raise ValueError('Vincula todos los tramos de cada modelo antes de exportar.')\n                assign(material,record)","                if material is None:\n                    name=record[0]\n                    if name not in owner:raise ValueError('Tramo omitido sin modelo de origen: '+name)\n                    buckets[owner[name]]['seen'].add(name)\n                else:assign(material,record)")
    # The pilot now remembers choices at the same UI-thread point as normal
    # delivery, not as evidence of browser receipt. No non-UI Fusion calls.
    patch("        # Only the browser declares successful validation, after receiving all bytes.\n    except InterruptedError:","        # Remember reviewed links only for the same document, independently of receipt.\n        common_pilot_identity(review)\n        warnings=save_review_links(review)\n        if warnings:ui.messageBox('\\n'.join(warnings),'LDHconnect '+VERSION)\n        # Only the browser declares successful validation, after receiving all bytes.\n    except InterruptedError:")
    return source.encode('utf-8')

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    parser=argparse.ArgumentParser()
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=here/'LDHconnectV2.py')
    args=parser.parse_args();args.output.write_bytes(build(args.base))
