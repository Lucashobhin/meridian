import { useEffect, useRef, useState, type FormEvent } from 'react';
import { displayName } from './display';
import type { Package, Service } from '../types';
import { Area, Select, Load, useData, errorText, money, fields, str, type Context } from '../ui';

type Stage = 'ESTABLISHMENT' | 'OPERATIONAL' | 'BOTH';
type Offering = { id: number; package_id: number; version: number; target_customers: string; applicable_stages: Stage;
    eligibility_criteria: string; deliverables: string; delivery_approach: string; commercial_notes: string; updated_at: string; updated_by: number };
type View = { package: Package; services: Service[]; offering: Offering | null };
const stages = [{value:'ESTABLISHMENT',label:'Establishment'}, {value:'OPERATIONAL',label:'Operational'}, {value:'BOTH',label:'Both stages'}];
const stageLabel = (v: Stage) => stages.find(s => s.value === v)?.label || v;
const textFields = [ ['target_customers', 'Target customers'], ['eligibility_criteria', 'Eligibility criteria'], ['deliverables', 'Expected deliverables'], ['delivery_approach', 'Delivery approach'], ['commercial_notes', 'Commercial notes'] ] as const;

export function OfferingActions({ctx, packageId}: {ctx: Context; packageId: number}) {
    const [mode,setMode] = useState<'view'|'edit'|null>(null);
    if (ctx.user.role === 'SCHOOL_ADMIN') return null;
    return <><div className="actions">
        <button type="button" className="secondary" onClick={() => setMode('view')}>View offering</button>
        {ctx.user.role === 'ADMIN' && <button type="button" className="secondary" onClick={() => setMode('edit')}>Edit offering</button>}
    </div>{mode && <OfferingDialog ctx={ctx} packageId={packageId} initialMode={mode} close={() => setMode(null)}/>}</>;
}

function OfferingDialog({ctx,packageId,initialMode,close}: {ctx:Context;packageId:number;initialMode:'view'|'edit';close:()=>void}) {
    const dialog = useRef<HTMLDialogElement>(null);
    const [mode,setMode] = useState(initialMode);
    const [saved,setSaved] = useState<View|null>(null);
    const [busy,setBusy] = useState(false);
    const [error,setError] = useState('');
    const pending = useRef(false);
    const preview = useRef<HTMLDivElement>(null);
    const resource = useData(signal => ctx.api.get<View>(`/package-offerings/${packageId}`,signal),[ctx.api,packageId]);
    useEffect(() => { const d=dialog.current; if(d&&!d.open)d.showModal(); return () => { if(d?.open)d.close(); }; },[]);
    async function save(e:FormEvent<HTMLFormElement>,view:View) {
        e.preventDefault();
        if(pending.current)return;
        const data = new FormData(e.currentTarget);
        setError(''); setBusy(true); pending.current=true;
        try {
            const result = await ctx.api.write<View>(`/package-offerings/${packageId}`,{
                ...fields(data,textFields.map(f=>f[0])), applicable_stages:str(data,'applicable_stages'), expected_version:view.offering?.version ?? 0
            },'PUT');
            setSaved(result); setMode('view'); ctx.notify('Partnership offering saved.');
        } catch(e) {setError(errorText(e));}
        finally {pending.current=false;setBusy(false);}
    }
    function print() {
        if(!preview.current)return;
        const win=window.open('','_blank','width=850,height=900');
        if(!win){setError('Allow pop-ups to print or save the offering as PDF.');return;}
        win.opener=null;
        const doc=win.document;
        doc.title='Meridian – Partnership offering';
        const css=doc.createElement('style');
        css.textContent='@page{margin:16mm} body{font:11pt/1.5 Arial,sans-serif;color:#172b29;max-width:780px;margin:25px auto;padding:0 12px} h1{font-size:23pt;line-height:1.15} h2{font-size:14pt;border-bottom:1px solid #b8c4c2;padding-bottom:5px;margin:24px 0 8px} h3{font-size:12pt;margin-bottom:4px} p{white-space:pre-wrap;overflow-wrap:anywhere;margin:5px 0 10px} .offering-block{break-inside:avoid} .offering-kicker{letter-spacing:2px;font-size:9pt} .offering-amount{font-size:20pt;font-weight:bold} .offering-note{border-top:1px solid #b8c4c2;margin-top:24px;padding-top:10px;font-size:9pt;color:#425551} @media print{body{margin:0;padding:0;max-width:none}}';
        doc.head.appendChild(css);
        doc.body.appendChild(doc.importNode(preview.current,true));
        win.focus(); win.print();
    }
    return <dialog ref={dialog} className="modal" onCancel={e=>{e.preventDefault();if(!busy)close();}}>
        <div className="modal-head"><h2>Partnership offering</h2><button type="button" className="icon-btn" aria-label="Close offering" disabled={busy} onClick={close}>×</button></div>
        {error && <div className="notice error" role="alert">{error} <button type="button" className="secondary" disabled={busy} onClick={()=>{setSaved(null);setError('');resource.retry();}}>Reload current offering</button></div>}
        <Load resource={resource}>{loaded=>{const view=saved||loaded; const o=view.offering;return mode==='edit' ?
            <form onSubmit={e=>void save(e,view)} key={`edit-${o?.version??0}`}>
                <p>Document the agreed offering for {displayName(view.package.name)}. This does not change the package or eligibility enforcement.</p>
                <fieldset disabled={busy}>
                    <Select name="applicable_stages" title="Applicable school stages" options={stages} initial={o?.applicable_stages}/>
                    {textFields.map(([key,title])=><Area key={key} name={key} title={title} initial={o?.[key]} required={key!=='commercial_notes'}/>)}
                </fieldset>
                <footer className="actions"><button type="button" className="secondary" disabled={busy} onClick={()=>{setError('');setMode('view');}}>Cancel</button><button disabled={busy}>{busy?'Saving…':'Save offering'}</button></footer>
            </form> : <>
                {!o&&<div className="notice">Offering details have not been configured. {ctx.user.role==='ADMIN'?'Define eligibility and deliverables before presenting this package.':'Ask an administrator to complete the offering.'}</div>}
                {(!view.package.is_active||view.services.some(s=>!s.is_active)||!view.services.length)&&<div className="notice error">This package or its services are unavailable. Review the catalog before presenting it.</div>}
                <div ref={preview} style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>
                    <p className="offering-kicker">MERIDIAN / PARTNERSHIP OFFERING</p>
                    <h1>{displayName(view.package.name)}</h1>
                    <p className="offering-amount">{money(view.package.annual_fee)}</p><p>{view.package.pricing_basis}</p>
                    <h2>Scope</h2><p>{view.package.description}</p>
                    {o&&<><h2>Target customers &amp; applicability</h2><p>{o.target_customers}</p><p>School stages: {stageLabel(o.applicable_stages)}</p><h2>Eligibility</h2><p>{o.eligibility_criteria}</p><h2>Expected deliverables</h2><p>{o.deliverables}</p><h2>Delivery approach</h2><p>{o.delivery_approach}</p></>}
                    <h2>Included services &amp; responsibilities</h2>
                    {view.services.map(s=><section key={s.id} className="offering-block"><h3>{displayName(s.name)}</h3><p>{s.description}</p><p><b>Provider:</b> {s.provider_responsibility}</p><p><b>School:</b> {s.school_responsibility}</p><p><b>Exclusions:</b> {s.exclusions}</p></section>)}
                    <h2>Commercial terms</h2><p><b>Support limits:</b> {view.package.support_limits}</p><p><b>Exclusions:</b> {view.package.exclusions}</p>{o?.commercial_notes&&<p>{o.commercial_notes}</p>}
                    <p className="offering-note">Indicative offering, subject to a mutually agreed contract. Advisory support does not constitute statutory approval or a guarantee of school outcomes. {o?`Offering version ${o.version}.`:'Offering incomplete.'}</p>
                </div>
                <footer className="actions">{ctx.user.role==='ADMIN'&&<button type="button" className="secondary" onClick={()=>{setError('');setMode('edit');}}>Edit offering</button>}<button type="button" disabled={!o||!view.package.is_active||view.services.some(s=>!s.is_active)||!view.services.length} onClick={print}>Print / Save as PDF</button></footer>
            </>;}}</Load>
    </dialog>;
}
