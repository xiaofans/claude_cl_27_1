import base64
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5


class RSAUtil:

    @staticmethod
    def encode_with_public_key_bytes(text: str, public_key_base64: str) -> bytes:
        # Java: Base64.decodeBase64(publicKey)
        key_bytes = base64.b64decode(public_key_base64)

        # Java: KeyFactory.getInstance("RSA").generatePublic(X509EncodedKeySpec)
        rsa_key = RSA.import_key(key_bytes)

        # Java: modulus.bitLength() / 8 - 11
        max_block_size = rsa_key.size_in_bytes() - 11

        cipher = PKCS1_v1_5.new(rsa_key)

        data = text.encode("utf-8")
        encrypted = b""

        # Java for-loop 分段加密
        for i in range(0, len(data), max_block_size):
            chunk = data[i:i + max_block_size]
            encrypted += cipher.encrypt(chunk)

        return encrypted

    @staticmethod
    def encode_with_public_key(text: str, public_key_base64: str) -> str:
        encrypted_bytes = RSAUtil.encode_with_public_key_bytes(text, public_key_base64)
        return base64.b64encode(encrypted_bytes).decode("utf-8")

    @staticmethod
    def encode_password(password: str) -> str:
        public_key = (
            "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDHdsyxT66pDG4p73yope7jxA92\n"
            "c0AT4qIJ/xtbBcHkFPK77upnsfDTJiVEuQDH+MiMeb+XhCLNKZGp0yaUU6GlxZdp\n"
            "+nLW8b7Kmijr3iepaDhcbVTsYBWchaWUXauj9Lrhz58/6AE/NF0aMolxIGpsi+ST\n"
            "2hSHPu3GSXMdhPCkWQIDAQAB"
        )
        return RSAUtil.encode_with_public_key(password, public_key)

if __name__ == "__main__":
    result = RSAUtil.encode_password("221104")
    print(result)