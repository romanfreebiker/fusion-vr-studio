"""Generate candidate single-file J100 from exact J99 + tested local transport."""
import argparse
from hashlib import sha256
from pathlib import Path
from textwrap import indent

J99_HASH='22673adef95b01944ea066835391f4a0bf25decbef7c21a0ca675b751ce6fec5'
RESOURCE_NAMES=('pilot.html','pilot.css','pilot.mjs','recipe-validation.mjs','draft-receiver.mjs')
def build(base, transfer, wiring):
    raw=Path(base).read_bytes()
    if sha256(raw).hexdigest()!=J99_HASH:raise ValueError('El respaldo J99 no coincide')
    source=raw.decode('utf-8')
    def patch(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError('Punto de integración ambiguo: '+old[:100])
        source=source.replace(old,new,1)
    patch("VERSION = 'V32-J99'","VERSION = 'V32-J100'  # Candidato local, no producción")
    patch("        self.app=app; self.command=command; self.rows=[]; self.manual_count=0; self.manual_names={}; self.split_rows={}; self.row_groups={}","        self.app=app; self.command=command; self.rows=[]; self.manual_count=0; self.manual_names={}; self.split_rows={}; self.row_groups={}\n        self.common_doc=app.activeDocument\n        self.common_design=adsk.fusion.Design.cast(app.activeProduct)\n        self.common_busy=False")
    patch("        envio.children.addBoolValueInput('save_concept_json','Guardar concepto LDH (JSON)',False,'',False)","        envio.children.addBoolValueInput('save_concept_json','Guardar concepto LDH (JSON)',False,'',False)\n        self.common_include_3d=envio.children.addBoolValueInput('common_include_3d','Incluir 3D en prueba local',True,'',True)\n        envio.children.addBoolValueInput('common_pilot_send','Probar envío completo (local)',False,'',False)\n        review_heading(envio.children,'common_pilot_info','Prueba de almacenamiento común','Receta + planos vinculados + 3D opcional. No guarda nada en la nube; el envío habitual sigue intacto.')")
    patch("            elif args.input.id=='save_concept_json':\n                deliver_review(self.review,export_json=True)","            elif args.input.id=='save_concept_json':\n                deliver_review(self.review,export_json=True)\n            elif args.input.id=='common_pilot_send':\n                deliver_common_pilot(self.review)")
    patch("        try: self.review.export_payload(include_geometry=False); args.areInputsValid=True","        if self.review.common_busy:\n            args.areInputsValid=False;return\n        try: self.review.export_payload(include_geometry=False); args.areInputsValid=True")
    patch("        try: deliver_review(self.review)\n        except Exception: _ui.messageBox(traceback.format_exc(),'LDHconnect '+VERSION)","        if self.review.common_busy:return\n        try: deliver_review(self.review)\n        except Exception: _ui.messageBox(traceback.format_exc(),'LDHconnect '+VERSION)")
    patch("    global _planos_session, _planos_event, _nestra_session, _nestra_event\n    sticker_follow_stop()","    global _planos_session, _planos_event, _nestra_session, _nestra_event\n    common_close_pilot()\n    sticker_follow_stop()")
    transfer=Path(transfer)
    transport=(transfer/'draft_transfer.py').read_text(encoding='utf-8')
    server=(transfer/'pilot_server.py').read_text(encoding='utf-8').replace('from draft_transfer import LocalTransfer\n','')
    start=server.index('def read_resources():')
    end=server.index('class PilotSession:',start)
    resources={name:(transfer/name).read_bytes() for name in RESOURCE_NAMES}
    server=server[:start]+'def read_resources():\n    return '+repr(resources)+'\n\n'+server[end:]
    runtime="\n\n# Embedded, generated from almacenamiento-comun/transferencia; keep local scope.\ndef _build_common_pilot_runtime():\n"+indent(transport+'\n'+server+'\nreturn build_bundle, PilotSession\n','    ')
    patch('class ExecuteReview(adsk.core.CommandEventHandler):',runtime+'\n\n'+Path(wiring).read_text(encoding='utf-8')+'\n\nclass ExecuteReview(adsk.core.CommandEventHandler):')
    return source.encode('utf-8')

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--transfer',type=Path,default=here.parent.parent/'transferencia')
    p.add_argument('--output',type=Path,default=here/'LDHconnectV2.py')
    args=p.parse_args()
    args.output.write_bytes(build(args.base,args.transfer,here/'common_pilot_addon.py'))
