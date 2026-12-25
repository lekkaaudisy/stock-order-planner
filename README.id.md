# Perencana Belanja Stok

Menentukan apa yang harus dibeli hari ini: barang apa, berapa banyak, dan mana yang ditunda kalau uangnya kurang. Aturannya lalu diuji lewat simulasi.

*[English version](README.md)* · **[Lihat laporan simulasi](reports/backtest.md)**

![Tiga cara belanja](reports/charts/policies.png)

> Semua data di repo ini fiktif, dibuat oleh [`scripts/generate_data.py`](scripts/generate_data.py) dari angka acak.

## Cara menentukannya

1. **Pemakaian** = (stok awal + barang masuk - stok akhir) / jumlah hari.
2. **Min dan max** = pemakaian × jumlah hari stok, diatur per kelompok barang di [`rules.toml`](rules.toml). Kalau kemasannya besar, max = min + satu kemasan.
3. **Beli** hanya kalau stok sudah di min atau di bawahnya, dalam kemasan utuh, sampai max.
4. **Jatah belanja:** semua barang dinaikkan ke min dulu, urut prioritas lalu sisa hari. Setelah itu baru ditambah sampai max. Sisa uang terbawa ke besok.

## Hasil simulasi

Batas stok dihitung dari 28 hari data, lalu diuji di 60 hari berikutnya.

- Kejadian barang habis 0,2%, dibanding 18,6% kalau baru beli saat hampir habis.
- Stok yang mengendap lebih sedikit daripada belanja dua kali seminggu, dan tidak ada barang kedaluwarsa.
- **Jatah belanja lebih menentukan daripada aturannya.** Jatah 4% di atas nilai pemakaian hampir tidak ada barang habis. Jatah 4% di bawahnya, lebih dari satu di antara sepuluh kali terjadi barang habis.

Hasil ini dari data karangan, jadi yang dibuktikan adalah caranya, bukan besar penghematan di outlet asli.

## Cara pakai

Butuh Python 3.11 ke atas.

```bash
pip install -e ".[dev]"
stock-planner plan --out output/order.csv
stock-planner plan --outlet "Kios Dahlia" --carry-over 50000
stock-planner backtest
pytest
```
