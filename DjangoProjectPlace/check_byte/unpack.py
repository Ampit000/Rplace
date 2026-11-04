import numpy as np


class Unpacker():
    def __init__(self,pixels: int, bytes: bytes | None = None):
        self.bytes = None
        self.pixels = pixels
        self.width = np.array([16, 8, 4, 2, 1], dtype=np.uint8)

    def unpack_new_bytes(self, bytes: bytes):
        self.bytes = bytes
        return self.matrix_multiplication()

    def unpack_bytes_to_list_number(self):
        number = np.frombuffer(self.bytes, dtype=np.uint8)
        return number

    def number_to_bits(self):
        number = self.unpack_bytes_to_list_number()
        bits_list = np.unpackbits(number)
        return bits_list

    def bits_cut(self):
        bits_list = self.number_to_bits()
        correct_bits_list = bits_list[:self.pixels * 5]
        return correct_bits_list

    def group_bits_list(self):
        correct_bits_list = self.bits_cut()
        sort_correct_bits_list = correct_bits_list.reshape(-1, 5)
        return sort_correct_bits_list

    def matrix_multiplication(self):
        width = self.width
        bits_list = self.group_bits_list()
        return np.dot(bits_list, width)

