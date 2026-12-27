"""Eligibility for a pre-write record question. Never grants permission.

This check handles the stored report plan and read milestones only. The
controller separately validates the original approval, exact outstanding
question, live inputs and destination, then requests a new approval.
"""
from receipt72 import _check, _number, _stamp
from report_receipt73 import _plan, _inputs


def waiting(job, marks):
    """True only for the first pause after all direct-report inputs were read."""
    try:
        _check(type(job) is dict and _number(job['id']) and job['status']=='paused'
               and job['pause'] is False and type(job['error']) is str
               and job['error'].startswith('待澄清。'))
        _stamp(job['time'])
        goal = job['goal']
        _check(type(goal) is str and 0 < len(goal) <= 1600 and '【用户补充】' not in goal)
        docs, _ = _inputs(job, marks, before_reason=True)
        _check('fromJob67' not in job['steps'][-3])
        _plan(job, list(docs))
        return True
    except (KeyError, IndexError, ValueError, TypeError, AttributeError, OverflowError, RecursionError):
        return False
