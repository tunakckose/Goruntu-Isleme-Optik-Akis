"""Paketin komut satırı başlatıcısı.

Örnekler:
  python calistir.py --kaynak Videolar/66374-517397767.mp4 --roi 800 400 300 200
  python calistir.py --mod spor --kaynak Videolar/plank.mp4 --baslangic 2.6 --bitis 35.2
  python calistir.py --mod guvenlik --kaynak 0
"""
from hareket_analizi.cli import main

if __name__ == "__main__":
    main()
