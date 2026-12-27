"""Check the relationship between two read-only snapshots. Never opens a file."""
import json
import re

from attachments57 import bind
from followup59 import validate_selection


def _require(condition):
    if not condition:
        raise ValueError('Invalid read-only source history')


def _selection(job, turn, origin=None):
    steps = job['steps']
    stage = steps[-2]
    names = stage['project56']['sources']
    _require(type(job['id']) is int and type(turn['job']) is int and job['id'] == turn['job']
             and type(turn['seq']) is int and turn['seq'] > 0 and turn['reply'] == ''
             and job['status'] == 'done' and not job['pause'] and not job['error']
             and [s['op'] for s in steps] == ['read'] * len(names) + ['reason', 'answer']
             and stage['output'] == '' and not stage['project56'].get('report66')
             and all('fromJob67' not in s and 'receipt67' not in s for s in steps)
             and all('reuse59' not in s for i, s in enumerate(steps) if i != len(steps)-2))
    if origin is None:
        _require('reuse59' not in stage)
    else:
        _require(type(stage.get('reuse59')) is int and stage['reuse59'] == origin
                 and (stage['project56'].get('compare64') or stage['project56'].get('compare65')))
    _require(json.loads(turn['files']) == names and bind(turn['ask'], names) == (job['goal'], '')
             and set(names) == set(job['sources']) == {s['path'] for s in steps[:-2]}
             and all(re.fullmatch('[0-9a-f]{64}', job['sources'][n]) for n in names))
    return names


def link(first, selected, latest, compared):
    """Require one explicit reuse, with zero or more removals in the original order.

    The caller must establish adjacency, visibility, proof validity and current
    file freshness separately. The returned counts never authorize an action.
    """
    try:
        names = _selection(first, selected)
        kept = _selection(latest, compared, first['id'])
        validate_selection(names, kept)
        _require(0 < first['id'] < latest['id'] and selected['seq'] < compared['seq']
                 and type(selected['chat']) is str and selected['chat'] == compared['chat']
                 and selected['chat'] and all(first['sources'][n] == latest['sources'][n] for n in kept))
        return dict(job=first['id'], original=len(names), retained=len(kept))
    except (KeyError, IndexError, TypeError, AttributeError, ValueError):
        raise ValueError('Invalid read-only source history') from None
