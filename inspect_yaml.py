import yaml, pprint
print('Reading data.yaml')
with open(r'C:\Users\Snehal Bandgar\SCare\SCare\data.yaml','r',encoding='utf-8') as f:
    data = f.read()
print('raw content:\n', data)
d = yaml.safe_load(data)
print('parsed dict:', d)
print('keys:', list(d.keys()))
