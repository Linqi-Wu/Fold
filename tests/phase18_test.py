"""Synthetic inputs shared by offline tests."""

def rule(**overrides):
    return dict(dict(name='销售日报',mode='auto',when='now',source='销售.xlsx',prefix='销售日报',
                     group='渠道',measure='金额',out='sheet',cpu=85,ram=90,game=''),**overrides)
