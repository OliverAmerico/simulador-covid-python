# Simulador COVID usando Autómatas Celulares

## Autor
Oliver Calcinas

## Descripción
Este proyecto simula la propagación del COVID-19 usando autómatas celulares en Python.

Cada celda de la cuadrícula representa una persona. La persona puede estar sana, infectada, recuperada o fallecida.

## Estados de la simulación
- Sano
- Infectado
- Recuperado
- Fallecido

## Parámetros configurables
- Tamaño de la población
- Número inicial de infectados
- Probabilidad de contagio
- Tiempo de recuperación
- Probabilidad de fallecimiento
- Número de iteraciones o días simulados

## Reglas de transición
- Una persona sana puede infectarse si tiene vecinos infectados.
- Una persona infectada puede recuperarse después de ciertos días.
- Una persona infectada puede fallecer según una probabilidad definida.
- Una persona recuperada permanece inmune.

## Librerías utilizadas
- Python 3
- PyQt6
- PyQtGraph
- NumPy

## Instalación
```bash
pip install -r requirements.txt