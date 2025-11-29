from PIL.ImageShow import show

from metrics.core import Plantoscopy


metrics = Plantoscopy('image_r.jpg')
result = metrics.calc_flatness()
print(result)

for path, res in result.items():
    if path != 'coefficient_alpha':
        show(res['image'], path)
