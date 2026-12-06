from decimal import Decimal
import unittest

from app import validar_producto


class ValidacionProducto(unittest.TestCase):
    def validar(self, precio="12.50", stock="2", codigo="prod-01", nombre="Cuaderno"):
        return validar_producto(codigo, nombre, stock, precio)

    def test_datos_validos(self):
        self.assertEqual(self.validar(), ([], "PROD-01", "Cuaderno", 2, Decimal("12.50")))

    def test_precio_y_stock_cero(self):
        self.assertEqual(self.validar(precio="0", stock="0"), ([], "PROD-01", "Cuaderno", 0, Decimal("0")))

    def test_precios_invalidos(self):
        for precio in ("-1", "NaN", "Infinity", "1e500", "1.001", "texto", "10000000000", ""):
            with self.subTest(precio=precio):
                self.assertTrue(self.validar(precio=precio)[0])

    def test_stock_invalido(self):
        for stock in ("-1", "1.5", "2147483648", "texto"):
            with self.subTest(stock=stock):
                self.assertTrue(self.validar(stock=stock)[0])

    def test_campos_obligatorios(self):
        self.assertEqual(len(self.validar(codigo="", nombre="  ")[0]), 2)


if __name__ == "__main__":
    unittest.main()
