import ddddocr

def test():
    ocr = ddddocr.DdddOcr()

    with open("test.jpg", 'rb') as f:
        image = f.read()

    res = ocr.classification(image)
    print(res)


if __name__ == "__main__":
    test()