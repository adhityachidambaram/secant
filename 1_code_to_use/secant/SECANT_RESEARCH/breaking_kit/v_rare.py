"""Report 10 item 2 (my own check): a changed number repeated by the errors without the setting's name."""
from v_out import runc, T, B
from v_num import say
for b, k in B:
    if k == 'wrong_key': continue
    for tag, msg, o, n, dt, extra in (
        ('guilty near, rare number', ' (waited 4750 ms)', 'retry_backoff_ms: 250', 'retry_backoff_ms: 4750', -300, []),
        ('guilty near, round number', ' (waited 3000 ms)', 'retry_backoff_ms: 250', 'retry_backoff_ms: 3000', -300, []),
        ('harmless far, rare number', ' (waited 4750 ms)', 'banner_ms: 250', 'banner_ms: 4750', -3000, []),
        ('guilty near beside an upgrade', ' (waited 4750 ms)', 'retry_backoff_ms: 250', 'retry_backoff_ms: 4750', -300, [dict(id='up', summary='Upgrade Python runtime', dt=-120)])):
        ch = [dict(id='g', summary='Tune the retry settings', before=o, after=n, dt=dt)] + extra
        a, _ = runc(tag, b, ch, edit=say(msg))
        T[tag, k, (a['root'] or '')[:8], a['band']] += 1
for k, v in sorted(T.items(), key=str): print('T', v, k)
