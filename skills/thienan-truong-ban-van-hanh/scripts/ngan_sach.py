#!/usr/bin/env python3
"""So sánh thực hiện với ngân sách và dự báo cả năm.

python ngan_sach.py ngan_sach.csv --nguong-pct 5 --nguong-tien 500 -o ngan_sach.xlsx
Cột: khoan_muc, loai (thu/chi), kh_nam, kh_luy_ke, tt_luy_ke  (tùy chọn: uoc_ca_nam, bien_doi)
bien_doi = co: chi phí chạy theo doanh thu (giá vốn, hoa hồng...). Công cụ so với kế hoạch đã chỉnh theo doanh thu thực tế,
để không gọi việc làm ít hơn là tiết kiệm. Có nhiều nguồn thu: ghi đúng tên khoản thu mà chi phí đó chạy theo (ví dụ Doanh thu xây lắp)
thay cho chữ co.
"""
import argparse

from openpyxl import Workbook

from xlsx_chung import (NEN_CANH_BAO, NEN_NHOM, TIEN, LoiDuLieu, an_toan, chay, chu, chuan_hoa, doc_bang, ghi_canh_bao, ghi_hang,
                        hang_tieu_de, luu, so, tieu_de, trang_in)


def lech(loai, kh, tt):
    """Dương = có lợi cho lợi nhuận."""
    return tt - kh if loai == "thu" else kh - tt


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("bang")
    p.add_argument("--nguong-pct", type=float, default=5)
    p.add_argument("--nguong-tien", type=float, required=True, help="chênh lệch đáng xem, cùng đơn vị với dữ liệu; gợi ý khoảng 5%% lãi kế hoạch lũy kế")
    p.add_argument("--theo-da", action="store_true", help="khoản thiếu ước cả năm thì kéo theo đà thực tế thay vì lấy phần kế hoạch còn lại")
    p.add_argument("-o", "--ra", default="ngan_sach.xlsx")
    a = p.parse_args()
    ds = []
    for d in doc_bang(a.bang, ["khoan_muc", "loai", "kh_nam", "kh_luy_ke", "tt_luy_ke"]):
        loai = chuan_hoa(d["loai"])
        if loai not in ("thu", "chi"):
            raise LoiDuLieu(f"Dòng {d['_hang']}: loai phải là thu hoặc chi")
        n, k, t = so(d, "kh_nam"), so(d, "kh_luy_ke"), so(d, "tt_luy_ke")
        if k > n:
            raise LoiDuLieu(f"Dòng {d['_hang']}: kế hoạch lũy kế lớn hơn kế hoạch năm")
        ds.append((chu(d, "khoan_muc"), loai, n, k, t, so(d, "uoc_ca_nam") if chu(d, "uoc_ca_nam") else None,
                   chuan_hoa(d.get("bien_doi"))))
    ds.sort(key=lambda x: x[1] != "thu")
    thu = {chuan_hoa(x[0]): (i, x) for i, x in enumerate(ds, 4) if x[1] == "thu"}
    for x in ds:
        if x[6] not in ("", "khong", "co") and x[6] not in thu:
            raise LoiDuLieu(f"{x[0]}: bien_doi phải là co, khong hoặc đúng tên một khoản thu trong bảng")
        if x[6] in thu and not thu[x[6]][1][3]:
            raise LoiDuLieu(f"{x[0]}: khoản thu làm gốc chưa có kế hoạch lũy kế nên không chỉnh theo được")
    ds = [(*x[:6], "" if x[6] == "khong" else x[6]) for x in ds]
    thieu = [x[0] for x in ds if x[5] is None]
    if a.theo_da:
        ds = [(*x[:5], x[2] * x[4] / x[3] if x[5] is None and x[3] else x[5], x[6]) for x in ds]
    kt, tt_ = sum(x[3] for x in ds if x[1] == "thu"), sum(x[4] for x in ds if x[1] == "thu")
    he_so = tt_ / kt if kt else 1.0
    hs = lambda b: thu[b][1][4] / thu[b][1][3] if b in thu else he_so  # noqa: E731
    if len(thu) > 1 and any(x[6] == "co" for x in ds):
        cb_nguon = "Có nhiều nguồn thu mà bien_doi ghi co: đang chỉnh theo TỔNG thu. Ghi tên khoản thu tương ứng để so đúng"
    else:
        cb_nguon = None
    cb = [cb_nguon] if cb_nguon else []

    wb = Workbook()
    ws = wb.active
    ws.title = "Thực hiện"
    tieu_de(ws, "THỰC HIỆN SO VỚI NGÂN SÁCH", 11)
    hang_tieu_de(ws, 3, ["Khoản mục", "Loại", "KH năm", "KH lũy kế", "TT lũy kế", "Chênh lệch (+ có lợi)", "% lệch", "Dự báo cả năm", "Dự báo so KH năm (+ có lợi)", "KH chỉnh theo doanh thu", "Lệch sau chỉnh (+ có lợi)"],
                 [36, 8, 18, 18, 18, 18, 10, 18, 20, 18, 18])
    dd = {k: TIEN for k in (3, 4, 5, 6, 8, 9, 10, 11)} | {7: "+0.0%;-0.0%;0.0%"}
    can_xem = []
    hsf = f'(SUMIF($B$4:$B${3 + len(ds)},"thu",$E$4:$E${3 + len(ds)})/SUMIF($B$4:$B${3 + len(ds)},"thu",$D$4:$D${3 + len(ds)}))'
    for i, (ten, loai, n, k, t, u, bien) in enumerate(ds, 4):
        dau = ("E{0}-D{0}", "H{0}-C{0}") if loai == "thu" else ("D{0}-E{0}", "C{0}-H{0}")
        ghi_hang(ws, i, [an_toan(ten), loai, n, k, t, "=" + dau[0].format(i), f'=IF(D{i}=0,"",F{i}/D{i})',
                         u if u is not None else f"=E{i}+C{i}-D{i}", "=" + dau[1].format(i),
                         (f"=D{i}*$E${thu[bien][0]}/$D${thu[bien][0]}" if bien in thu else f"=D{i}*{hsf}") if bien and kt else None, f"=J{i}-E{i}" if bien and kt else None], dd)
        if bien:
            k *= hs(bien)
        l = lech(loai, k, t)
        if bien and kt:
            ws.cell(i, 6).number_format = '#,##0" (*)";-#,##0" (*)"'
        # Giá vốn lệch vài phần trăm đã là số tiền lớn: khoản biến đổi chỉ xét ngưỡng tiền.
        if abs(l) >= a.nguong_tien and (bien or k == 0 or abs(l) / k * 100 >= a.nguong_pct):
            can_xem.append((abs(l), f"{ten}: {'có lợi' if l > 0 else 'bất lợi'} {abs(l):,.0f}" + (f" ({abs(l) / k * 100:.1f}%)" if k else "") + (" sau khi chỉnh kế hoạch theo doanh thu thực tế" if bien else "")))
            if l < 0:
                ws.cell(i, 11 if bien else 6).fill = NEN_CANH_BAO
    c = 3 + len(ds)
    ln = lambda x: f'=SUMIF($B$4:$B${c},"thu",{x}4:{x}{c})-SUMIF($B$4:$B${c},"chi",{x}4:{x}{c})'  # noqa: E731
    ghi_hang(ws, c + 1, ["CHÊNH LỆCH THU - CHI", None, ln("C"), ln("D"), ln("E"), f"=E{c + 1}-D{c + 1}",
                         f'=IF(D{c + 1}=0,"",F{c + 1}/ABS(D{c + 1}))', ln("H"), f"=H{c + 1}-C{c + 1}"], dd, dam=True, nen=NEN_NHOM)
    if kt and any(x[6] for x in ds):
        cb.append("(*) Chi phí chạy theo doanh thu: đọc cột Lệch sau chỉnh, không đọc cột Chênh lệch")
    if thieu:
        cb.append(f"{len(thieu)} khoản chưa có ước cả năm, " + ("đang kéo theo đà thực tế" if a.theo_da else "đang giả định phần còn lại đúng kế hoạch (thêm --theo-da để kéo theo thực tế)") + f": {', '.join(thieu[:6])}")
    if any("gia_von" in chuan_hoa(x[0]) and not x[6] for x in ds):
        cb.append("Giá vốn chưa ghi bien_doi = co: thấp hơn kế hoạch có thể chỉ vì doanh thu hụt")
    ghi_canh_bao(ws, c + 3, cb)
    trang_in(ws)
    luu(wb, a.ra)

    dau = lambda x: 1 if x[1] == "thu" else -1  # noqa: E731
    db = sum(dau(x) * (x[5] if x[5] is not None else x[4] + x[2] - x[3]) for x in ds)
    print(f"Đã ghi {a.ra}")
    print(f"  Thu trừ chi: lũy kế KH {sum(dau(x) * x[3] for x in ds):,.0f}, TT {sum(dau(x) * x[4] for x in ds):,.0f}; "
          f"cả năm KH {sum(dau(x) * x[2] for x in ds):,.0f}, dự báo {db:,.0f}")
    for _, t in sorted(can_xem, reverse=True):
        print("  Cần giải thích:", t)
    if kt and any(x[6] for x in ds):
        bd_kh = sum(x[3] for x in ds if x[6])
        gia = sum(x[4] - x[3] * hs(x[6]) for x in ds if x[6])
        print(f"  Lãi hụt (-) hoặc tăng (+) vì: doanh thu {(tt_ - kt) * (1 - bd_kh / kt):+,.0f}; chi phí biến đổi trên mỗi đồng doanh thu {-gia:+,.0f}; "
              + "; ".join(f"{x[0]} {x[3] - x[4]:+,.0f}" for x in ds if x[1] == "chi" and not x[6]))


if __name__ == "__main__":
    chay(main)
