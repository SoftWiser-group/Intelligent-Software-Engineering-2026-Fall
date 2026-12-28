"""Create the documentation PNG diagrams using only the standard library."""

from pathlib import Path
from struct import pack
from zlib import compress, crc32

# Each hexadecimal digit describes a row of a compact 4 by 5 bitmap font.
FONT = {
    'A': '699f9', 'B': 'e9e9e', 'C': '69896', 'D': 'e999e', 'E': 'f8e8f',
    'G': '78b97', 'H': '99f99', 'I': 'e444e', 'K': '9aca9', 'L': '8888f',
    'N': '9db99', 'O': '69996', 'P': 'e9e88', 'Q': '699a5', 'R': 'e9ea9',
    'S': '7861e', 'T': 'f4444', 'U': '99996', 'V': '999a4', 'W': '99bd9',
    'Y': '99444', '1': '4c44e', '2': 'e168f', '3': 'e161e', '-': '00f00', ' ': '00000',
}

WIDTH, HEIGHT = 680, 144
BACKGROUND = bytes((244, 247, 250))
BORDER = bytes((56, 98, 125))
FILL = bytes((220, 234, 244))
TEXT = bytes((23, 37, 54))


class Diagram:
    def __init__(self):
        self.pixels = bytearray(BACKGROUND * (WIDTH * HEIGHT))

    def rectangle(self, left, top, width, height, color):
        for y in range(top, top + height):
            start = (y * WIDTH + left) * 3
            self.pixels[start:start + width * 3] = color * width

    def box(self, left, top, label):
        width, height = 150, 34
        self.rectangle(left, top, width, height, BORDER)
        self.rectangle(left + 2, top + 2, width - 4, height - 4, FILL)
        x = left + (width - (len(label) * 10 - 2)) // 2
        y = top + (height - 10) // 2
        for letter in label:
            for row, value in enumerate(FONT[letter]):
                for col in range(4):
                    if int(value, 16) & (8 >> col):
                        self.rectangle(x + col * 2, y + row * 2, 2, 2, TEXT)
            x += 10

    def arrow(self, left, right, start, end):
        center = (left + right) // 2
        self.rectangle(left, start, center - left, 2, BORDER)
        self.rectangle(center, min(start, end), 2, abs(start - end) + 2, BORDER)
        self.rectangle(center, end, right - center - 3, 2, BORDER)
        for step in range(6):
            self.rectangle(right - 7 + step, end - 5 + step, 1, 12 - step * 2, BORDER)

    def png(self):
        def chunk(name, data):
            return pack('>I', len(data)) + name + data + pack('>I', crc32(name + data))

        stride = WIDTH * 3
        pixels = b''.join(b'\0' + self.pixels[i:i + stride]
                          for i in range(0, len(self.pixels), stride))
        header = pack('>IIBBBBB', WIDTH, HEIGHT, 8, 2, 0, 0, 0)
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) +
                chunk(b'IDAT', compress(pixels, 9)) + chunk(b'IEND', b''))


def draw(root, name, boxes, arrows):
    diagram = Diagram()
    for box in boxes:
        diagram.box(*box)
    for arrow in arrows:
        diagram.arrow(*arrow)
    (root / f'{name}.png').write_bytes(diagram.png())


def main():
    root = Path(__file__).resolve().parent
    for name, suffix, driver in (('db', 'DB', 'DB-API DRIVER'), ('pg', 'PG', 'PYGRESQL')):
        draw(root, f'dependencies_{name}',
             [(12, 25, f'POOLED{suffix}'), (12, 85, f'PERSISTENT{suffix}'),
              (265, 55, f'STEADY{suffix}'), (518, 55, driver)],
             [(162, 265, 42, 72), (162, 265, 102, 72), (415, 518, 72, 72)])
    draw(root, 'pooled',
         [(12, 25, 'WORKER 1'), (12, 85, 'WORKER 2'), (265, 55, 'POOL'),
          (518, 25, 'CONNECTION 1'), (518, 85, 'CONNECTION 2')],
         [(162, 265, 42, 72), (162, 265, 102, 72), (415, 518, 72, 42), (415, 518, 72, 102)])
    draw(root, 'persistent',
         [(12, 25, 'THREAD 1'), (12, 85, 'THREAD 2'), (265, 25, 'STEADYDB 1'),
          (265, 85, 'STEADYDB 2'), (518, 25, 'CONNECTION 1'), (518, 85, 'CONNECTION 2')],
         [(162, 265, 42, 42), (162, 265, 102, 102), (415, 518, 42, 42), (415, 518, 102, 102)])


if __name__ == '__main__':
    main()
