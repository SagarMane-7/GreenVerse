"""Inventory-input accounting framework; image indices never become carbon stocks.

The supported calculation consumes externally measured tonnes of carbon. A method
record must explicitly prescribe this accounting family and its applicability.
Registration is a human-review assertion, not validation of the cited methodology.
"""
from datetime import date
from decimal import Decimal
import math


def quantify(method, inputs, farm):
    if not method or not method.get('active'):
        return dict(status='METHODOLOGY_REQUIRED', estimated_tco2e=None,
                    eligible_for_credit_issuance=False)
    if method.get('crop_type') and method['crop_type']!=farm.get('crop_type'):
        return dict(status='METHODOLOGY_REQUIRED', estimated_tco2e=None,
                    eligible_for_credit_issuance=False)
    if method.get('region') and method['region']!=farm.get('country'):
        return dict(status='METHODOLOGY_REQUIRED', estimated_tco2e=None,
                    eligible_for_credit_issuance=False)
    config=method['formula_config']
    import json
    if isinstance(config,str): config=json.loads(config)
    required=('baseline_carbon_tonnes','current_carbon_tonnes','project_emissions_tco2e','leakage_tco2e','uncertainty_fraction','buffer_fraction','inventory_reference','period_start','period_end')
    missing=[key for key in required if key not in inputs or inputs[key] is None]
    if (config.get('family')!='measured_stock_difference' or not method.get('source_reference')
        or not farm.get('area_hectares') or missing):
        return dict(status='METHODOLOGY_REQUIRED', estimated_tco2e=None,
                    eligible_for_credit_issuance=False, missing_inputs=missing)
    try:
        for k in required[:6]:
            if isinstance(inputs[k],bool) or not math.isfinite(float(inputs[k])) or float(inputs[k])<0: raise ValueError()
        if inputs['uncertainty_fraction']>=1 or inputs['buffer_fraction']>=1 or not str(inputs['inventory_reference']).strip(): raise ValueError()
        start,end=date.fromisoformat(inputs['period_start']),date.fromisoformat(inputs['period_end'])
        if start>=end or (method.get('effective_date') and start<date.fromisoformat(method['effective_date'])): raise ValueError()
        d=lambda key:Decimal(str(inputs[key]))
        gross=(d('current_carbon_tonnes')-d('baseline_carbon_tonnes'))*Decimal(44)/Decimal(12)
        before_deductions=gross-d('project_emissions_tco2e')-d('leakage_tco2e')
        uncertainty_deduction=before_deductions*d('uncertainty_fraction')
        after_uncertainty=before_deductions-uncertainty_deduction
        buffer_deduction=after_uncertainty*d('buffer_fraction')
        net=after_uncertainty-buffer_deduction
        return dict(status='ESTIMATED_REQUIRES_REVIEW', gross_tco2e=float(gross),
                    project_emissions_tco2e=float(d('project_emissions_tco2e')),
                    leakage_tco2e=float(d('leakage_tco2e')),
                    uncertainty_deduction_tco2e=float(uncertainty_deduction),
                    buffer_deduction_tco2e=float(buffer_deduction),
                    net_tco2e=float(net), estimated_tco2e=float(net),
                    eligible_for_credit_issuance=False, methodology_id=method['id'],
                    methodology_version=method['version'], methodology_reference=method['source_reference'],
                    source='COMPUTED', input_provenance='USER_PROVIDED',
                    inventory_reference=inputs['inventory_reference'], inputs=inputs,
                    note='External inventory and methodology applicability require independent approval. Negative stock change is retained.')
    except (ValueError,TypeError,OverflowError):
        return dict(status='INVALID_METHODOLOGY_INPUTS',estimated_tco2e=None,eligible_for_credit_issuance=False)


def evaluate_issuance_eligibility(method, result, validation_status, evidence_status):
    """Fail closed when the registry/calculation lacks issuance-grade method evidence."""
    reasons=[]
    missing=[]
    reference=method.get('source_reference') if method else None
    if evidence_status!='EVIDENCE_APPROVED':
        reasons.append('Evidence has not been approved independently.')
    if not method:
        missing.append('Registered methodology record')
    else:
        if not method.get('active'):
            reasons.append('Registered methodology is inactive.')
        if not reference:
            missing.append('Cited methodology source/reference')
        config=method.get('formula_config')
        if isinstance(config,str):
            import json
            try: config=json.loads(config)
            except ValueError: config={}
        family=config.get('family') if isinstance(config,dict) else None
        if family=='measured_stock_difference':
            reasons.append('measured_stock_difference is a generic estimate formula, not an established credit-issuance methodology.')
        elif family is None:
            missing.append('Supported methodology formula and applicability rules')
        if method.get('issuance_methodology_recognized') is not True:
            missing.append('External recognition/approval record for a credit-issuance methodology')
        if method.get('issuance_rules_verified') is not True:
            missing.append('Verified version-specific issuance rules, including additionality, permanence, and risk tests where required by the cited method')
        stored_snapshot=result.get('methodology_snapshot') or {}
        current_snapshot={
            'id':method.get('id'), 'name':method.get('name'), 'version':method.get('version'),
            'crop_type':method.get('crop_type'), 'region':method.get('region'),
            'source_reference':reference, 'effective_date':method.get('effective_date'),
            'formula_type':family,
        }
        if stored_snapshot!=current_snapshot:
            reasons.append('Methodology registration differs from the version used to calculate this estimate.')
    if validation_status!='VALIDATED':
        reasons.append('Independent methodology validation is not complete.')
    net=result.get('net_tco2e')
    if isinstance(net,bool) or not isinstance(net,(int,float)) or not math.isfinite(net) or net<=0:
        reasons.append('Net estimated tCO2e must be positive and finite.')
    if result.get('eligible_for_credit_issuance') is not True:
        reasons.append('CarbonMethodology has not established issuance eligibility for this estimate.')
    eligible=not reasons and not missing
    return {
        'eligible':eligible,
        'reasons':reasons,
        'missing_requirements':missing,
        'methodology_reference':reference,
        'validation_status':validation_status,
    }
