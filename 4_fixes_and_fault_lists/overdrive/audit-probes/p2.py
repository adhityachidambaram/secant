import sys; sys.path.insert(0,'/root/w/scripts'); from mk import *
B='/root/w/b/'
raw_orders(B+'d_healthy'); raw_orders(B+'d_low',report_factor=.8)
raw_orders(B+'d_ledger_by_region',ledger_rows='region')
raw_orders(B+'d_low_ledger_by_region',ledger_rows='region',report_factor=.8)
ddmm=lambda s: '/'.join(reversed(s.split('-')))
raw_orders(B+'d_ddmmyyyy',datefmt=ddmm,n=20)
raw_orders(B+'d_low_ddmmyyyy',datefmt=ddmm,n=20,report_factor=.8)
services(B+'s_base'); services(B+'s_logs20k',log_scale=20000); services(B+'s_logs20k_notrace',log_scale=20000,traces=False); services(B+'s_notrace',traces=False)
