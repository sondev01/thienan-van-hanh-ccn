#!/usr/bin/env python3
"""So số đo (điện, nước thải, nhiệt độ, sai lệch trắc đạc...) với ngưỡng cho phép, cảnh báo vượt và gần vượt.

python so_nguong.py so_do.csv nguong.csv --gan 10 -o so_nguong.xlsx
so_do.csv : thoi_diem, diem_do, thong_so, gia_tri
nguong.csv: thong_so, dvt, duoi, tren, nguon   (để trống duoi hoặc tren nếu không có; nguon: giấy phép, quy trình, nhà sản xuất)
--gan: cảnh báo sớm khi số đo cách giới hạn không quá bấy nhiêu % (của bề rộng dải nếu có cả duoi và tren)
"""
import argparse

from openpyxl import Workbook

from xlsx_chung import (NEN_CANH_BAO, NEN_NHAP, LoiDuLieu, an_toan, chay, chu, chuan_hoa, doc_bang, ghi_canh_bao, ghi_hang, hang_tieu_de, luu, so, tieu_de, trang_in)


def danh_gia(x, duoi, tren, gan):
    if (duoi is not None and x < duoi) or (tren is not None and x > tren):
        return "VƯỢT"
    # Có đủ hai đầu thì lấy % bề rộng dải; một đầu thì lấy % độ lớn của ngưỡng (đúng cả khi ngưỡng âm).
    le = (lambda n: (tren - duoi) * gan / 100) if None not in (duoi, tren) else (lambda n: abs(n) * gan / 100)
    if (tren is not None and x >= tren - le(tren)) or (duoi is not None and x <= duoi + le(duoi)):
        return "Gần ngưỡng"
    return "Đạt"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("so_do")
    p.add_argument("nguong")
    p.add_argument("--gan", type=float, default=10)
    p.add_argument("-o", "--ra", default="so_nguong.xlsx")
    a = p.parse_args()
    ng, cb = {}, []
    for d in doc_bang(a.nguong, ["thong_so", "dvt", "duoi", "tren", "nguon"]):
        t = chu(d, "thong_so")
        duoi, tren = (so(d, c, am=True) if chu(d, c) else None for c in ("duoi", "tren"))
        if t in ng or (duoi is None and tren is None):
            raise LoiDuLieu(f"Ngưỡng dòng {d['_hang']}: thông số lặp hoặc không có ngưỡng nào")
        ng[t] = (chu(d, "dvt"), duoi, tren, chu(d, "nguon"))
        if not chu(d, "nguon"):
            cb.append(f"Ngưỡng {t} chưa ghi nguồn")
        elif "minh_hoa" in chuan_hoa(chu(d, "nguon")):
            cb.append(f"Ngưỡng {t} là SỐ MINH HỌA: thay bằng giấy phép, quy trình hoặc tiêu chuẩn dự án, chưa được dùng để kết luận đạt")
    wb = Workbook()
    ws = wb.active
    ws.title = "So ngưỡng"
    cot = ["Thời điểm", "Điểm đo", "Thông số", "ĐVT", "Giá trị", "Ngưỡng dưới", "Ngưỡng trên", "Kết quả"]
    tieu_de(ws, "SO SỐ ĐO VỚI NGƯỠNG", len(cot))
    hang_tieu_de(ws, 3, cot, [18, 24, 18, 10, 12, 13, 13, 16])
    for i, d in enumerate(doc_bang(a.so_do, ["thoi_diem", "diem_do", "thong_so", "gia_tri"]), 4):
        t, trong = chu(d, "thong_so"), not chu(d, "gia_tri")
        if t not in ng:
            kq, dvt, duoi, tren = "Chưa có ngưỡng", "", None, None
        else:
            dvt, duoi, tren, _ = ng[t]
            kq = "Thiếu số đo" if trong else danh_gia(so(d, "gia_tri", am=True), duoi, tren, a.gan)
        nhan = f"{chu(d, 'thoi_diem')} {chu(d, 'diem_do')} {t}"
        ghi_hang(ws, i, [an_toan(chu(d, "thoi_diem")), an_toan(chu(d, "diem_do")), an_toan(t), dvt, None if trong else so(d, "gia_tri", am=True), duoi, tren, kq])
        if kq != "Đạt":
            ws.cell(i, 8).fill = NEN_CANH_BAO if kq == "VƯỢT" else NEN_NHAP
            cb.append(f"{nhan}: {kq}" + ("" if trong else f", đo {so(d, 'gia_tri', am=True):g} {dvt}"))
    ghi_canh_bao(ws, ws.max_row + 2, cb)
    if not cb:
        print("Tất cả số đo đạt")
    trang_in(ws)
    luu(wb, a.ra)
    print(f"Đã ghi {a.ra}")


if __name__ == "__main__":
    chay(main)
