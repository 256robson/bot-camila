import unittest

from bot_ofertas.identity import InvalidCpfError, format_cpf, normalize_cpf


class CpfValidationTests(unittest.TestCase):
    def test_normalizes_and_formats_valid_cpf(self):
        self.assertEqual(normalize_cpf("529.982.247-25"), "52998224725")
        self.assertEqual(format_cpf("52998224725"), "529.982.247.25")

    def test_rejects_bad_digits_and_repeated_sequences(self):
        for value in ("529.982.247-26", "00000000000", "123", "5299822472a"):
            with self.subTest(value=value), self.assertRaises(InvalidCpfError):
                normalize_cpf(value)

    def test_accepts_the_algorithm_example(self):
        self.assertEqual(normalize_cpf("11122233396"), "11122233396")


if __name__ == "__main__":
    unittest.main()