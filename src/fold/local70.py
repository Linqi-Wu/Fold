"""One in-process, single-use preview for an unconfigured standalone installation.

Never sends work to the general assistant, model queue, scheduler or desktop.
The capability shown to this client expires with the session. It is separate
from the persisted scope fingerprint used for the ordinary workflow checks.
"""
from dataclasses import dataclass
import secrets

import allow70
import approvals
from agent import require
import inline68
import pending69

EXPIRED = ('本次预览已失效，请重新提交正文和新文件名。'
           ' / This preview is no longer available. Submit the text and a new filename again.')
BUSY = ('请等待模型配置或其他任务结束。 / Wait for model setup or the current task to finish.')


@dataclass(frozen=True)
class Preview:
    job: int
    chat: str
    scope: str
    token: str


class Local:
    def __init__(self, controller, archive):
        self.controller = controller
        self.archive = archive
        self.preview = None

    def clear(self):
        self.preview = None
        if self.archive is not None:
            with self.archive.lock:
                self.archive.pending69 = None

    def decorate(self, item):
        """Never present a stored workflow fingerprint as an initial-setup approval."""
        if item is None:
            return
        issued = self.preview
        allowed = bool(issued and item.get('id') == issued.job and item.get('review') == 'pending'
                       and item.get('state') == 'planned' and item.get('literal68')
                       and item.get('ticket') == issued.scope)
        item['local70'] = allowed
        item['ticket'] = issued.token if allowed else ''

    def _scope(self, job_id):
        w = self.controller.w
        job = w.job(job_id)
        require(job['status']=='planned' and not job['pause'] and not w.milestones(job_id), EXPIRED)
        inline68.validate(w, job, {}, reviewing=True)
        return approvals.ticket(job)

    def _ask(self, message, focus, updated):
        archive, c = self.archive, self.controller
        prior = archive.pending69
        try:
            require(not isinstance(prior,pending69.PendingReport), EXPIRED)
            here = bool(prior and prior.chat == message.get('thread47'))
            naming = here and isinstance(prior,pending69.PendingName)
            kind = allow70.ask(message, here and not naming, naming=naming)
        except Exception:
            archive.pending69 = None
            raise
        sid = message['thread47']
        if sid:
            archive.chat(sid)
        self.preview = None

        def issued(job):
            chat = archive.linked(job)
            require(chat and (not sid or chat == sid), EXPIRED)
            self.preview = Preview(job, chat, self._scope(job), secrets.token_hex(32))
            focus(job)

        if kind == 'literal':
            archive.pending69 = None
            archive.private = []
            require(inline68.request(message), EXPIRED)
            try:
                job = c.w.submit(message['text'], literal=True)
            except inline68.Occupied:
                pending69.offer_name(archive,c,message,updated)
                raise
            sid = archive.append(sid, message['text'], job=job)
            issued(job)
            updated(archive.view(c.w,sid))
        else:
            # These follow-ups are handled entirely by the conversation's local
            # clarification path. There is no fallback if the reference expired.
            try:
                require(pending69.dispatch(archive,c,message,issued,updated), EXPIRED)
            except pending69.NeedText:
                return

    def _decide(self, message, focus, updated):
        job, token, yes = allow70.decision(message)
        issued = self.preview
        require(issued and job == issued.job and secrets.compare_digest(issued.token,token), EXPIRED)
        require(self.archive.linked(job)==issued.chat and self._scope(job)==issued.scope, EXPIRED)
        w = self.controller.w
        focus(job)
        approvals.decide(w,job,issued.scope,yes)
        self.preview = None
        if yes:
            w.resume(job,literal_ticket=issued.scope)
        updated(self.archive.view(w,issued.chat))

    def handle(self, message, focus, updated):
        require(self.archive is not None and str(self.controller.w.root)==self.archive.root, EXPIRED)
        with self.archive.lock:
            if message.get('action') == 'ask':
                try:
                    self._ask(message,focus,updated)
                except pending69.NeedName:
                    # The user must see the original refusal as well as the
                    # follow-up in history. No approval has been issued.
                    raise
                except Exception:
                    self.clear()
                    raise
            else:
                self._decide(message,focus,updated)
