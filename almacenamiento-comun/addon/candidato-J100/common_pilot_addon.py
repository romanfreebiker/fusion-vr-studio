# J100: isolated development-only handoff. No publication or save.
_common_pilot_session = None
_common_pilot_runtime = None

def common_close_pilot():
    global _common_pilot_session
    session=_common_pilot_session
    _common_pilot_session=None
    if session is not None:
        session.close()

def common_pilot_identity(review):
    # The review belongs to the design active at its creation.
    doc=review.common_doc
    if review.graphics_closed or not doc.isValid or review.app.activeDocument!=doc:
        raise ValueError('Ha cambiado el documento. Reabre Despiece MM.')
    design=adsk.fusion.Design.cast(review.app.activeProduct)
    if not design or not design.isValid or design!=review.common_design:
        raise ValueError('Ha cambiado el diseño activo. Reabre Despiece MM.')
    data=doc.dataFile if doc.isSaved else None
    if data and data.id:
        return {'id':data.id,'revision':data.versionNumber}
    return None

def common_pilot_bundle(review, build_bundle, progress=None):
    """Run on the Fusion UI thread. Snapshot only; never save assignments or cloud data."""
    source=common_pilot_identity(review)
    payload=review.export_payload()
    files=ldh_planos.linked_plan_files(review.common_doc)
    if files:
        if source is None:raise ValueError('Guarda y sincroniza el diseño para vincular sus planos.')
        ldh_planos.check_plan_files(files)
    with tempfile.TemporaryDirectory(prefix='LDH_CONFIG_PILOT_') as folder:
        model=None
        if review.common_include_3d.value:
            title=(re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',review.name.value.strip()).strip('. ') or 'Diseño')[:120].rstrip('. ')
            model=Path(folder)/(title+'.glb')
            def report(i,n,name):
                if progress:progress(i,n,name)
                if common_pilot_identity(review)!=source:raise ValueError('Cambió la revisión del diseño. Reabre Despiece MM.')
            eskala_export_glb(review.common_design,model,report)
        if common_pilot_identity(review)!=source:raise ValueError('Cambió la revisión del diseño. Reabre Despiece MM.')
        bundle=build_bundle(payload,files,model,source=source)
        if common_pilot_identity(review)!=source:raise ValueError('Cambió la revisión del diseño. Reabre Despiece MM.')
        return bundle

def deliver_common_pilot(review):
    global _common_pilot_session, _common_pilot_runtime
    if review.common_busy or review.graphics_closed:return
    ui=review.app.userInterface
    dlg=None
    review.common_busy=True
    review.graphics_busy=True
    try:
        # Only one transfer per add-in. Explicit retry replaces the previous local session.
        common_close_pilot()
        if _common_pilot_runtime is None:
            _common_pilot_runtime=_build_common_pilot_runtime()
        build_bundle,PilotSession=_common_pilot_runtime
        if review.common_include_3d.value:
            dlg=ui.createProgressDialog();dlg.isCancelButtonShown=True
            dlg.show('LDH · Preparando prueba local','Exportando 3D',0,100,0)
        def report(i,n,name):
            if dlg:
                dlg.progressValue=int(i/max(1,n)*95)
                dlg.message='Exportando '+name
                adsk.doEvents()
                if dlg.wasCancelled:raise InterruptedError('Exportación cancelada.')
        bundle=common_pilot_bundle(review,build_bundle,report)
        if dlg:dlg.progressValue=100;dlg.hide();dlg=None
        session=PilotSession(bundle)
        _common_pilot_session=session
        if not webbrowser.open(session.url,new=2):
            common_close_pilot()
            raise ValueError('No se pudo abrir la página local de Configuración.')
        # Only the browser declares successful validation, after receiving all bytes.
    except InterruptedError:
        pass
    except Exception as exc:
        common_close_pilot()
        ui.messageBox('Prueba local no completada: '+str(exc),'LDHconnect '+VERSION)
    finally:
        if dlg:
            try:dlg.hide()
            except Exception:pass
        review.graphics_busy=False
        review.common_busy=False
