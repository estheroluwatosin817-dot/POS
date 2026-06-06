import os

images = {
    'mouse.ppm': (200, 100, 100),
    'headphones.ppm': (100, 200, 100),
    'mug.ppm': (100, 100, 200),
    'notebook.ppm': (220, 180, 100),
    'lamp.ppm': (180, 100, 220),
    'charger.ppm': (100, 220, 180),
    'wallet.ppm': (220, 100, 180),
    'bottle.ppm': (100, 180, 220),
    'shoes.ppm': (200, 80, 80),
    'keyboard.ppm': (80, 200, 120),
    'backpack.ppm': (120, 100, 220),
    'planner.ppm': (180, 220, 100),
}
size = 32
folder = 'images'
os.makedirs(folder, exist_ok=True)
for name, color in images.items():
    path = os.path.join(folder, name)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f'P3\n{size} {size}\n255\n')
        r, g, b = color
        line = f'{r} {g} {b} '
        f.write(line * (size * size))
print('Created', len(images), 'product image files in', folder)
