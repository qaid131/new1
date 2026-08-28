import os
import re
import shutil
from datetime import datetime, date
from typing import Dict, List, Any, Optional
import openpyxl
from openpyxl.cell.cell import MergedCell
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

class ExcelManager:
    """
    회계 엑셀 데이터베이스 양방향 연동 및 수식 보존 관리자
    """
    def __init__(self, file_path: str):
        self.file_path = os.path.abspath(file_path)
        self.workspace_dir = os.path.dirname(self.file_path)
        self.backup_dir = os.path.join(self.workspace_dir, ".backup")
        os.makedirs(self.backup_dir, exist_ok=True)
        
        self.sheet_dashboard = "연간_지출요약_대시보드"
        self.sheet_ledger = "지출결의_원장데이터"
        self.sheet_codes = "코드및기준정보"

    def is_file_locked(self) -> bool:
        """파일이 다른 프로세스(예: Excel)에 의해 잠겨있는지 확인"""
        if not os.path.exists(self.file_path):
            return False
        try:
            with open(self.file_path, "r+b"):
                return False
        except (PermissionError, IOError):
            return True

    def create_backup(self) -> Optional[str]:
        """쓰기 전 안전 백업 생성 (최대 20개 유지)"""
        if not os.path.exists(self.file_path):
            return None
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"backup_{timestamp}.xlsx"
        backup_path = os.path.join(self.backup_dir, backup_filename)
        shutil.copy2(self.file_path, backup_path)
        
        # 20개 초과 백업 파일 정리
        try:
            backups = sorted(
                [f for f in os.listdir(self.backup_dir) if f.startswith("backup_") and f.endswith(".xlsx")],
                reverse=True
            )
            for old_file in backups[20:]:
                os.remove(os.path.join(self.backup_dir, old_file))
        except Exception:
            pass
            
        return backup_filename

    def list_backups(self) -> List[Dict[str, Any]]:
        """사용 가능한 백업 목록 반환"""
        if not os.path.exists(self.backup_dir):
            return []
        files = []
        for f in os.listdir(self.backup_dir):
            if f.startswith("backup_") and f.endswith(".xlsx"):
                full_path = os.path.join(self.backup_dir, f)
                stat = os.stat(full_path)
                files.append({
                    "filename": f,
                    "size": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                })
        return sorted(files, key=lambda x: x["created_at"], reverse=True)

    def restore_backup(self, backup_filename: str) -> bool:
        """선택한 백업으로 복원"""
        backup_path = os.path.join(self.backup_dir, backup_filename)
        if not os.path.exists(backup_path):
            raise FileNotFoundError("백업 파일을 찾을 수 없습니다.")
        if self.is_file_locked():
            raise PermissionError("엑셀 파일이 열려 있어 복원할 수 없습니다. 엑셀을 닫고 다시 시도해 주세요.")
        
        # 현재 상태를 백업한 후 복원
        self.create_backup()
        shutil.copy2(backup_path, self.file_path)
        return True

    def get_codes_and_references(self, wb: Optional[openpyxl.Workbook] = None) -> Dict[str, Any]:
        """코드 및 기준정보 추출"""
        close_after = False
        if wb is None:
            wb = openpyxl.load_workbook(self.file_path, data_only=True)
            close_after = True

        res = {
            "departments": [],      # {code, name}
            "accounts": [],         # {code, name, category}
            "payment_methods": [],  # {code, name}
            "proof_types": [],      # {code, name}
            "statuses": ["승인완료", "결재대기", "반려"]
        }

        if self.sheet_codes in wb.sheetnames:
            ws = wb[self.sheet_codes]
            for r in range(5, ws.max_row + 1):
                dep_c, dep_n = ws.cell(r, 2).value, ws.cell(r, 3).value
                if dep_c and dep_n:
                    res["departments"].append({"code": str(dep_c).strip(), "name": str(dep_n).strip()})

                acc_c, acc_n, acc_cat = ws.cell(r, 5).value, ws.cell(r, 6).value, ws.cell(r, 7).value
                if acc_c and acc_n:
                    res["accounts"].append({"code": str(acc_c).strip(), "name": str(acc_n).strip(), "category": str(acc_cat or "").strip()})

                pay_c, pay_n = ws.cell(r, 9).value, ws.cell(r, 10).value
                if pay_c and pay_n:
                    res["payment_methods"].append({"code": str(pay_c).strip(), "name": str(pay_n).strip()})

                prf_c, prf_n = ws.cell(r, 12).value, ws.cell(r, 13).value
                if prf_c and prf_n:
                    res["proof_types"].append({"code": str(prf_c).strip(), "name": str(prf_n).strip()})
                    
                st_v = ws.cell(r, 15).value
                if st_v and str(st_v).strip() not in res["statuses"]:
                    res["statuses"].append(str(st_v).strip())

        if close_after:
            wb.close()

        # 기본값 안전장치 (시트 누락 대비)
        if not res["departments"]:
            res["departments"] = [
                {"code": "DEP-01", "name": "경영지원팀"},
                {"code": "DEP-02", "name": "인사총무팀"},
                {"code": "DEP-03", "name": "영업1팀"},
                {"code": "DEP-04", "name": "영업2팀"},
                {"code": "DEP-05", "name": "마케팅팀"},
                {"code": "DEP-06", "name": "개발연구소"},
                {"code": "DEP-07", "name": "디자인팀"}
            ]
        if not res["accounts"]:
            res["accounts"] = [
                {"code": "ACC-101", "name": "복리후생비", "category": "판매비와관리비"},
                {"code": "ACC-102", "name": "여비교통비", "category": "판매비와관리비"},
                {"code": "ACC-103", "name": "접대비", "category": "판매비와관리비"},
                {"code": "ACC-104", "name": "소모품비", "category": "판매비와관리비"},
                {"code": "ACC-105", "name": "지급수수료", "category": "판매비와관리비"},
                {"code": "ACC-106", "name": "도서인쇄비", "category": "판매비와관리비"},
                {"code": "ACC-107", "name": "통신비", "category": "판매비와관리비"},
                {"code": "ACC-108", "name": "광고선전비", "category": "판매비와관리비"},
                {"code": "ACC-109", "name": "임차료", "category": "판매비와관리비"},
                {"code": "ACC-110", "name": "회의비", "category": "판매비와관리비"},
                {"code": "ACC-111", "name": "교육훈련비", "category": "판매비와관리비"},
                {"code": "ACC-112", "name": "차량유지비", "category": "판매비와관리비"}
            ]

        return res

    def _parse_date(self, val: Any) -> str:
        """날짜 값을 YYYY-MM-DD 문자열로 통일"""
        if val is None or val == "" or val == "-":
            return ""
        if isinstance(val, (datetime, date)):
            return val.strftime("%Y-%m-%d")
        val_str = str(val).strip()
        if "T" in val_str:
            return val_str.split("T")[0]
        if re.match(r"^\d{4}-\d{2}-\d{2}", val_str):
            return val_str[:10]
        return val_str

    def _parse_int(self, val: Any) -> int:
        """숫자 값을 int로 변환"""
        if val is None or val == "" or str(val).startswith("="):
            return 0
        try:
            return int(float(str(val).replace(",", "").strip()))
        except (ValueError, TypeError):
            return 0

    def load_records(self) -> List[Dict[str, Any]]:
        """원장 데이터 시트에서 모든 지출결의 레코드 로드"""
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"엑셀 파일을 찾을 수 없습니다: {self.file_path}")

        wb = openpyxl.load_workbook(self.file_path, data_only=True)
        if self.sheet_ledger not in wb.sheetnames:
            wb.close()
            raise ValueError(f"시트 '{self.sheet_ledger}'를 찾을 수 없습니다.")

        ws = wb[self.sheet_ledger]
        records = []

        # Row 4 is Header, Data starts at Row 5
        for r in range(5, ws.max_row + 1):
            col_b = ws.cell(r, 2).value
            if col_b is None or str(col_b).strip() == "":
                continue
            
            # 합계 행(■ 합 계...)은 제외
            if "합 계" in str(col_b) or "합계" in str(col_b):
                continue

            exp_id = str(col_b).strip()
            exp_date = self._parse_date(ws.cell(r, 3).value)
            acc_date = self._parse_date(ws.cell(r, 4).value)
            dept = str(ws.cell(r, 5).value or "").strip()
            requester = str(ws.cell(r, 6).value or "").strip()
            position = str(ws.cell(r, 7).value or "").strip()
            acc_subject = str(ws.cell(r, 8).value or "").strip()
            description = str(ws.cell(r, 9).value or "").strip()
            
            supply_val = self._parse_int(ws.cell(r, 10).value)
            vat_val = self._parse_int(ws.cell(r, 11).value)
            
            # 합계금액 (셀 값 또는 공급가액 + 부가세)
            total_val = self._parse_int(ws.cell(r, 12).value)
            if total_val == 0 and (supply_val > 0 or vat_val > 0):
                total_val = supply_val + vat_val

            payment_method = str(ws.cell(r, 13).value or "").strip()
            proof_type = str(ws.cell(r, 14).value or "").strip()
            status = str(ws.cell(r, 15).value or "결재대기").strip()
            pay_date = self._parse_date(ws.cell(r, 16).value)
            remarks = str(ws.cell(r, 17).value or "").strip()
            if remarks == "None":
                remarks = ""

            records.append({
                "id": exp_id,
                "expense_date": exp_date,
                "account_date": acc_date,
                "department": dept,
                "requester": requester,
                "position": position,
                "account_subject": acc_subject,
                "description": description,
                "supply_amount": supply_val,
                "vat_amount": vat_val,
                "total_amount": total_val,
                "payment_method": payment_method,
                "proof_type": proof_type,
                "status": status,
                "scheduled_pay_date": pay_date,
                "remarks": remarks
            })

        wb.close()
        return records

    def calculate_statistics(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """원장 레코드 기반 실시간 통계 및 차트 데이터 집계"""
        total_count = len(records)
        total_amount = sum(r["total_amount"] for r in records)
        approved_amount = sum(r["total_amount"] for r in records if r["status"] == "승인완료")
        pending_amount = sum(r["total_amount"] for r in records if r["status"] == "결재대기")
        rejected_amount = sum(r["total_amount"] for r in records if r["status"] == "반려")

        # 월별 통계 (1월 ~ 12월)
        monthly_stats = {m: {"month": f"{m}월", "count": 0, "supply": 0, "vat": 0, "total": 0, "approved": 0} for m in range(1, 13)}
        
        # 부서별 통계
        dept_stats = {}
        # 계정과목별 통계
        account_stats = {}
        # 상태별 통계
        status_stats = {"승인완료": {"count": 0, "amount": 0}, "결재대기": {"count": 0, "amount": 0}, "반려": {"count": 0, "amount": 0}}
        # 결제수단별 통계
        pay_stats = {}

        for r in records:
            # 월 계산 (지출일자 기준)
            if r["expense_date"]:
                try:
                    month_num = int(r["expense_date"].split("-")[1])
                    if 1 <= month_num <= 12:
                        m_entry = monthly_stats[month_num]
                        m_entry["count"] += 1
                        m_entry["supply"] += r["supply_amount"]
                        m_entry["vat"] += r["vat_amount"]
                        m_entry["total"] += r["total_amount"]
                        if r["status"] == "승인완료":
                            m_entry["approved"] += r["total_amount"]
                except Exception:
                    pass

            # 부서
            d = r["department"] or "미지정"
            if d not in dept_stats:
                dept_stats[d] = {"name": d, "count": 0, "amount": 0, "approved": 0}
            dept_stats[d]["count"] += 1
            dept_stats[d]["amount"] += r["total_amount"]
            if r["status"] == "승인완료":
                dept_stats[d]["approved"] += r["total_amount"]

            # 계정과목
            acc = r["account_subject"] or "기타"
            if acc not in account_stats:
                account_stats[acc] = {"name": acc, "count": 0, "amount": 0}
            account_stats[acc]["count"] += 1
            account_stats[acc]["amount"] += r["total_amount"]

            # 상태
            st = r["status"] or "결재대기"
            if st not in status_stats:
                status_stats[st] = {"count": 0, "amount": 0}
            status_stats[st]["count"] += 1
            status_stats[st]["amount"] += r["total_amount"]

            # 결제수단
            pm = r["payment_method"] or "기타"
            if pm not in pay_stats:
                pay_stats[pm] = {"name": pm, "count": 0, "amount": 0}
            pay_stats[pm]["count"] += 1
            pay_stats[pm]["amount"] += r["total_amount"]

        # 부서별 점유율 계산
        dept_list = list(dept_stats.values())
        for item in dept_list:
            item["percentage"] = round((item["amount"] / total_amount * 100), 2) if total_amount > 0 else 0
        dept_list.sort(key=lambda x: x["amount"], reverse=True)

        # 계정과목별 순위 정렬
        account_list = list(account_stats.values())
        for item in account_list:
            item["percentage"] = round((item["amount"] / total_amount * 100), 2) if total_amount > 0 else 0
        account_list.sort(key=lambda x: x["amount"], reverse=True)

        return {
            "summary": {
                "total_count": total_count,
                "total_amount": total_amount,
                "approved_amount": approved_amount,
                "pending_amount": pending_amount,
                "rejected_amount": rejected_amount,
                "approved_count": status_stats["승인완료"]["count"],
                "pending_count": status_stats["결재대기"]["count"],
                "rejected_count": status_stats["반려"]["count"],
            },
            "monthly": list(monthly_stats.values()),
            "departments": dept_list,
            "accounts": account_list,
            "statuses": status_stats,
            "payment_methods": list(pay_stats.values())
        }

    def get_all_data(self) -> Dict[str, Any]:
        """프론트엔드 초기 렌더링에 필요한 전체 데이터 반환"""
        records = self.load_records()
        stats = self.calculate_statistics(records)
        codes = self.get_codes_and_references()
        backups = self.list_backups()
        
        file_stat = os.stat(self.file_path) if os.path.exists(self.file_path) else None

        return {
            "records": records,
            "statistics": stats,
            "codes": codes,
            "backups": backups,
            "file_info": {
                "path": self.file_path,
                "name": os.path.basename(self.file_path),
                "last_modified": datetime.fromtimestamp(file_stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S") if file_stat else "",
                "is_locked": self.is_file_locked()
            }
        }

    def generate_next_id(self, records: Optional[List[Dict[str, Any]]] = None) -> str:
        """신규 결의번호 자동 채번 (EXP-2025-XXXX)"""
        if records is None:
            records = self.load_records()
        
        current_year = datetime.now().year
        max_seq = 0
        pattern = re.compile(rf"EXP-{current_year}-(\d+)", re.IGNORECASE)
        alt_pattern = re.compile(r"EXP-\d{4}-(\d+)", re.IGNORECASE)

        for r in records:
            exp_id = r.get("id", "")
            m = pattern.match(exp_id)
            if m:
                seq = int(m.group(1))
                if seq > max_seq:
                    max_seq = seq
            else:
                m2 = alt_pattern.match(exp_id)
                if m2:
                    seq = int(m2.group(1))
                    if seq > max_seq:
                        max_seq = seq

        next_seq = max_seq + 1
        return f"EXP-{current_year}-{next_seq:04d}"

    def save_all_records(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        원장 데이터를 엑셀에 안전하게 저장하고 수식 및 서식을 갱신
        """
        if self.is_file_locked():
            raise PermissionError("현재 엑셀 파일이 Microsoft Excel 등 다른 프로그램에서 열려 있습니다. 엑셀을 저장 및 종료한 후 다시 시도해 주세요.")

        # 1. 자동 백업 생성
        backup_file = self.create_backup()

        # 2. OpenPyXL로 로드 (수식 보존)
        wb = openpyxl.load_workbook(self.file_path, data_only=False)
        if self.sheet_ledger not in wb.sheetnames:
            wb.close()
            raise ValueError(f"시트 '{self.sheet_ledger}'가 존재하지 않습니다.")

        ws = wb[self.sheet_ledger]

        # 기본 서식 스타일 복사 (Row 5 기준)
        sample_row = 5
        sample_fonts = [ws.cell(sample_row, c).font for c in range(1, 18)]
        sample_alignments = [ws.cell(sample_row, c).alignment for c in range(1, 18)]
        sample_borders = [ws.cell(sample_row, c).border for c in range(1, 18)]

        # 병합된 셀 중 5행 이상인 범위 해제
        merged_ranges_to_remove = [r for r in list(ws.merged_cells.ranges) if r.min_row >= 5]
        for r in merged_ranges_to_remove:
            ws.unmerge_cells(str(r))

        # 기존 5행 이후 모든 셀 내용 비우기
        max_r = max(ws.max_row, 155)
        for r in range(5, max_r + 5):
            for c in range(1, 18):
                cell = ws.cell(row=r, column=c)
                if not isinstance(cell, MergedCell):
                    cell.value = None
                    cell.fill = PatternFill(fill_type=None)

        # 날짜 포맷 변환 헬퍼
        def to_date_obj(date_str):
            if not date_str or date_str == "-":
                return None
            try:
                dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
                return dt
            except Exception:
                return date_str

        # 3. 레코드 쓰기
        cur_row = 5
        for item in records:
            ws.cell(cur_row, 2, item.get("id", ""))
            
            exp_d = to_date_obj(item.get("expense_date"))
            acc_d = to_date_obj(item.get("account_date"))
            ws.cell(cur_row, 3, exp_d)
            ws.cell(cur_row, 4, acc_d)
            
            ws.cell(cur_row, 5, item.get("department", ""))
            ws.cell(cur_row, 6, item.get("requester", ""))
            ws.cell(cur_row, 7, item.get("position", ""))
            ws.cell(cur_row, 8, item.get("account_subject", ""))
            ws.cell(cur_row, 9, item.get("description", ""))
            
            supply_amt = self._parse_int(item.get("supply_amount", 0))
            vat_amt = self._parse_int(item.get("vat_amount", 0))
            ws.cell(cur_row, 10, supply_amt)
            ws.cell(cur_row, 11, vat_amt)
            # 합계금액은 엑셀 수식 보존 (=J{row}+K{row})
            ws.cell(cur_row, 12, f"=J{cur_row}+K{cur_row}")
            
            ws.cell(cur_row, 13, item.get("payment_method", ""))
            ws.cell(cur_row, 14, item.get("proof_type", ""))
            ws.cell(cur_row, 15, item.get("status", "결재대기"))
            
            sched_d = to_date_obj(item.get("scheduled_pay_date"))
            ws.cell(cur_row, 16, sched_d if sched_d is not None else "-")
            ws.cell(cur_row, 17, item.get("remarks", ""))

            # 서식 적용
            for c in range(1, 18):
                cell = ws.cell(cur_row, c)
                if not isinstance(cell, MergedCell):
                    if sample_fonts[c-1]:
                        cell.font = Font(
                            name=sample_fonts[c-1].name or "맑은 고딕",
                            size=sample_fonts[c-1].size or 10,
                            bold=sample_fonts[c-1].bold,
                            color=sample_fonts[c-1].color
                        )
                    if sample_alignments[c-1]:
                        cell.alignment = Alignment(
                            horizontal=sample_alignments[c-1].horizontal or "left",
                            vertical="center"
                        )
                    if sample_borders[c-1]:
                        thin = Side(border_style="thin", color="D9D9D9")
                        cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)

            # 숫자 및 날짜 포맷
            ws.cell(cur_row, 10).number_format = "#,##0"
            ws.cell(cur_row, 11).number_format = "#,##0"
            ws.cell(cur_row, 12).number_format = "#,##0"
            if isinstance(exp_d, datetime):
                ws.cell(cur_row, 3).number_format = "yyyy-mm-dd"
            if isinstance(acc_d, datetime):
                ws.cell(cur_row, 4).number_format = "yyyy-mm-dd"
            if isinstance(sched_d, datetime):
                ws.cell(cur_row, 16).number_format = "yyyy-mm-dd"

            cur_row += 1

        last_data_row = cur_row - 1
        if last_data_row < 5:
            last_data_row = 5

        # 4. 원장 합계 행 작성 (cur_row)
        total_row = cur_row
        ws.cell(total_row, 2, "■ 합 계 (전체 건수 및 총액)")
        ws.cell(total_row, 10, f"=SUM(J5:J{last_data_row})")
        ws.cell(total_row, 11, f"=SUM(K5:K{last_data_row})")
        ws.cell(total_row, 12, f"=SUM(L5:L{last_data_row})")

        # B~I 병합
        ws.merge_cells(start_row=total_row, start_column=2, end_row=total_row, end_column=9)

        # 합계 행 스타일
        total_fill = PatternFill(start_color="F2F4F8", end_color="F2F4F8", fill_type="solid")
        bold_font = Font(name="맑은 고딕", size=10, bold=True)
        double_bottom = Border(
            top=Side(style="thin", color="000000"),
            bottom=Side(style="double", color="000000"),
            left=Side(style="thin", color="D9D9D9"),
            right=Side(style="thin", color="D9D9D9")
        )
        for c in range(1, 18):
            cell = ws.cell(total_row, c)
            if not isinstance(cell, MergedCell):
                cell.fill = total_fill
                cell.font = bold_font
                cell.border = double_bottom
                if c in (10, 11, 12):
                    cell.number_format = "#,##0"
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                elif c == 2:
                    cell.alignment = Alignment(horizontal="center", vertical="center")

        # 5. [연간_지출요약_대시보드] 시트 수식 동기화
        if self.sheet_dashboard in wb.sheetnames:
            ws_dash = wb[self.sheet_dashboard]
            # 상단 KPI 카드 수식
            ws_dash.cell(6, 2, f"=COUNTA(지출결의_원장데이터!B5:B{last_data_row})")
            ws_dash.cell(6, 5, f"=SUM(지출결의_원장데이터!L5:L{last_data_row})")
            ws_dash.cell(6, 8, f'=SUMIF(지출결의_원장데이터!O5:O{last_data_row}, "승인완료", 지출결의_원장데이터!L5:L{last_data_row})')
            ws_dash.cell(6, 11, f'=SUMIF(지출결의_원장데이터!O5:O{last_data_row}, "결재대기", 지출결의_원장데이터!L5:L{last_data_row})')

            # 월별 표 수식 (행 11~22)
            days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
            for m in range(1, 13):
                r_idx = 10 + m
                last_day = days_in_month[m - 1]
                # 공급가액 (C)
                ws_dash.cell(r_idx, 3, f'=SUMIFS(지출결의_원장데이터!$J$5:$J${last_data_row}, 지출결의_원장데이터!$C$5:$C${last_data_row}, ">="&DATE(2025,{m},1), 지출결의_원장데이터!$C$5:$C${last_data_row}, "<="&DATE(2025,{m},{last_day}))')
                # 부가세 (D)
                ws_dash.cell(r_idx, 4, f'=SUMIFS(지출결의_원장데이터!$K$5:$K${last_data_row}, 지출결의_원장데이터!$C$5:$C${last_data_row}, ">="&DATE(2025,{m},1), 지출결의_원장데이터!$C$5:$C${last_data_row}, "<="&DATE(2025,{m},{last_day}))')
                # 합계 (E = C+D)
                ws_dash.cell(r_idx, 5, f"=C{r_idx}+D{r_idx}")
                # 건수 (F)
                ws_dash.cell(r_idx, 6, f'=COUNTIFS(지출결의_원장데이터!$C$5:$C${last_data_row}, ">="&DATE(2025,{m},1), 지출결의_원장데이터!$C$5:$C${last_data_row}, "<="&DATE(2025,{m},{last_day}))')
                # 승인금액 (G)
                ws_dash.cell(r_idx, 7, f'=SUMIFS(지출결의_원장데이터!$L$5:$L${last_data_row}, 지출결의_원장데이터!$C$5:$C${last_data_row}, ">="&DATE(2025,{m},1), 지출결의_원장데이터!$C$5:$C${last_data_row}, "<="&DATE(2025,{m},{last_day}), 지출결의_원장데이터!$O$5:$O${last_data_row}, "승인완료")')

            # 부서별 표 수식 (행 11~17)
            depts = ["경영지원팀", "인사총무팀", "영업1팀", "영업2팀", "마케팅팀", "개발연구소", "디자인팀"]
            for idx, dept_name in enumerate(depts):
                r_idx = 11 + idx
                # 지출건수 (J)
                ws_dash.cell(r_idx, 10, f'=COUNTIF(지출결의_원장데이터!$E$5:$E${last_data_row}, "{dept_name}")')
                # 총 지출금액 (K)
                ws_dash.cell(r_idx, 11, f'=SUMIF(지출결의_원장데이터!$E$5:$E${last_data_row}, "{dept_name}", 지출결의_원장데이터!$L$5:$L${last_data_row})')
                # 비중 (L)
                ws_dash.cell(r_idx, 12, f"=K{r_idx}/$K$18")

        # 6. 파일 저장
        wb.save(self.file_path)
        wb.close()

        return {
            "success": True,
            "backup_file": backup_file,
            "record_count": len(records),
            "last_row": last_data_row
        }
