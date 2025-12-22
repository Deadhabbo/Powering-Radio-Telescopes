import sys
from math import ceil
from typing import Union

from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QSpinBox, QDoubleSpinBox, QCheckBox, QPushButton, QWidget,
    QGroupBox, QFormLayout, QComboBox
)
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt
from Interfaz import MainWindow

class ParamDialog(QDialog):


    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowIcon(QIcon("Iconos/antena.png"))
        self.setWindowTitle("Parámetros - Estimador")
        self.setModal(True)
        self.resize(420, 320)

        main_layout = QVBoxLayout(self)

        # --- Panel básico (n, D, cryo) ---
        basic_group = QGroupBox("Parámetros básicos")
        basic_layout = QFormLayout()

        self.spin_n = QSpinBox()
        self.spin_n.setMinimum(1)
        self.spin_n.setMaximum(5000)
        self.spin_n.setValue(1)

        self.spin_D = QDoubleSpinBox()
        self.spin_D.setMinimum(0.1)
        self.spin_D.setMaximum(1000)
        self.spin_D.setDecimals(2)
        self.spin_D.setValue(1)

        self.chk_cryo = QCheckBox("Cryo cooling")
        self.chk_cryo.setChecked(False)

        basic_layout.addRow("Número de antenas (n):", self.spin_n)
        basic_layout.addRow("Diámetro (m):", self.spin_D)
        basic_layout.addRow("Cryo:", self.chk_cryo)
        basic_group.setLayout(basic_layout)

        main_layout.addWidget(basic_group)

        # --- Botón para desplegar panel Pro ---
        self.btn_toggle_pro = QPushButton("Mostrar más opciones")
        self.btn_toggle_pro.setCheckable(True)
        self.btn_toggle_pro.toggled.connect(self._toggle_pro)
        main_layout.addWidget(self.btn_toggle_pro)

        # --- Panel Pro (oculto por defecto) ---
        self.pro_widget = QGroupBox("Opciones Pro")
        self.pro_widget.setVisible(False)
        pro_layout = QFormLayout()

        self.spin_eff = QDoubleSpinBox()
        self.spin_eff.setRange(0.01, 1.0)
        self.spin_eff.setSingleStep(0.01)
        self.spin_eff.setDecimals(3)
        self.spin_eff.setValue(0.93)

        self.combo_location = QComboBox()
        self.combo_location.addItem("PV + PEMFC", 1)
        self.combo_location.addItem("PV + BESS", 2)

        self.spin_radiation = QDoubleSpinBox()
        self.spin_radiation.setRange(10.0, 2000.0)
        self.spin_radiation.setDecimals(1)
        self.spin_radiation.setValue(1000.0)

        pro_layout.addRow("Eficiencia del sistema:", self.spin_eff)
        pro_layout.addRow("Modalidad (location):", self.combo_location)
        pro_layout.addRow("Irradiación (W/m²):", self.spin_radiation)

        self.pro_widget.setLayout(pro_layout)
        main_layout.addWidget(self.pro_widget)

        # --- Botones inferiores ---
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_estimar = QPushButton("Estimar")
        self.btn_estimar.clicked.connect(self._on_estimar)
        btn_layout.addWidget(self.btn_estimar)

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_layout)


        self._opened_window = None

    def _toggle_pro(self, checked: bool):

        self.pro_widget.setVisible(checked)
        if checked:
            self.btn_toggle_pro.setText("Ocultar opciones extra")
        else:
            self.btn_toggle_pro.setText("Mostrar opciones extra")

    def _on_estimar(self):

        n = int(self.spin_n.value())
        D = float(self.spin_D.value())
        cryo = bool(self.chk_cryo.isChecked())

        # Valores Pro (si están visibles, tomar, si no tomar defaults)
        eficiency = float(self.spin_eff.value())
        location = int(self.combo_location.currentData())
        radiation = float(self.spin_radiation.value())

        # Crear y mostrar la ventana principal con los parámetros
        self._opened_window = MainWindow(n=n, D=D, cryo=cryo, eficiency=eficiency, location=location, radiation=radiation)
        self._opened_window.show()

        # Cerrar el diálogo pero mantener la app abierta (aceptar)
        self.accept()


def main():
    app = QApplication(sys.argv)

    dlg = ParamDialog()
    if dlg.exec() == QDialog.DialogCode.Accepted:
        if dlg._opened_window is not None:
            sys.exit(app.exec())
        else:

            sys.exit(0)


if __name__ == "__main__":
    main()
