from odoo import models, fields
from datetime import datetime

class EventHotelBookingXlsx(models.AbstractModel):
    _name = 'report.custom_events.event_hotel_booking_xlsx'
    _inherit = "report.report_xlsx.abstract"
    _description = 'Event Hotel Booking XLSX'

    def generate_xlsx_report(self, workbook, data, events):
        sheet = workbook.add_worksheet('Hotel Booking')

        # ===== Formats =====
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 16,
            'align': 'center',
            'valign': 'vcenter',
        })

        date_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'font_size': 10,
        })

        header_format = workbook.add_format({
            'bold': True,
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#2f75b5',
            'color': 'white'
        })

        cell_format = workbook.add_format({
            'border': 1,
            'align': 'center',
        })

        # ===== Title =====
        if not events:
            sheet = workbook.add_worksheet('Hotel Booking')
            sheet.write(0, 0, 'No events selected')
            return

        event = events[0]
        event_name = event.name or ''
        date_begin = event.date_begin and fields.Datetime.to_string(event.date_begin) or ''
        date_end = event.date_end and fields.Datetime.to_string(event.date_end) or ''

        title_text = f"Event Name: {event_name}   |   Date: {date_begin} - {date_end}"

        title_format = workbook.add_format({
            'bold': True,
            'font_size': 14,
            'align': 'left',
            'valign': 'vcenter',
        })

        # دمج أول صف على عرض الجدول كله
        sheet.merge_range(0, 0, 0, 16, title_text, title_format)

        # ===== Table Header =====
        headers = [
            'COMPANY', 'ADL', 'CH', 'INF', 'HOTEL', 'ROOM',
            'PICK UP', 'ACT', 'SIZE', 'NAT',
            'GUIDE','Driver', 'TRANSFER', 'BOAT',
            'EGP', '$', '€', 'REMARKS'
        ]

        header_row = 3
        for col, header in enumerate(headers):
            sheet.write(header_row, col, header, header_format)
            sheet.set_column(col, col, 18)

        # ===== Data =====
        row = header_row + 1

        for event in events:
            for reg in event.registration_ids:
                sheet.write(row, 0, reg.partner_id.name or '', cell_format)
                sheet.write(row, 1, reg.adult, cell_format)
                sheet.write(row, 2, reg.child, cell_format)
                sheet.write(row, 3, reg.infant, cell_format)
                sheet.write(row, 4, reg.hotel_id.name or '', cell_format)
                sheet.write(row, 5, reg.room_number or '', cell_format)
                sheet.write(row, 6, str(reg.pickup_time or ''), cell_format)
                sheet.write(row, 7, reg.event_ticket_id.name or '', cell_format)
                sheet.write(row, 8, reg.size or '', cell_format)
                sheet.write(row, 9, reg.nationality_id.name or '', cell_format)

                guides = ', '.join(reg.guide_ids.mapped('name'))
                sheet.write(row, 10, guides, cell_format)

                sheet.write(row, 11, reg.driver_id.name or '', cell_format)

                sheet.write(row, 12, reg.transfer or '', cell_format)
                sheet.write(row, 13, reg.vehicle_id.name or '', cell_format)

                sheet.write(row, 14, '', cell_format)
                sheet.write(row, 15, '', cell_format)
                sheet.write(row, 16, '', cell_format)
                sheet.write(row, 17, reg.remarks or '', cell_format)

                row += 1


    def get_report_filename(self, docids, data):
        event = self.env['event.event'].browse(docids[:1])
        return event.name or 'Event Hotel Booking'



class EventHotelBookingRegistrationXlsx(models.AbstractModel):
    _name = 'report.custom_events.event_hotel_booking_registration_xlsx'
    _inherit = "report.report_xlsx.abstract"
    _description = 'Event Hotel Booking XLSX (From Registration)'

    def generate_xlsx_report(self, workbook, data, registrations):
        sheet = workbook.add_worksheet('Hotel Booking')

        # ===== Formats =====
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 14,
            'align': 'left',
            'valign': 'vcenter',
        })

        header_format = workbook.add_format({
            'bold': True,
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#2f75b5',
            'color': 'white'
        })

        cell_format = workbook.add_format({
            'border': 1,
            'align': 'center',
        })

        # ===== Title =====
        if not registrations:
            sheet = workbook.add_worksheet('Hotel Booking')
            sheet.write(0, 0, 'No registrations selected')
            return

        event = registrations[0].event_id
        title_text = (
            f"Event Name: {event.name or ''}   |   "
            f"Date: {event.date_begin or ''} - {event.date_end or ''}"
        )

        sheet.merge_range(0, 0, 0, 16, title_text, title_format)

        # ===== Headers =====
        headers = [
            'COMPANY', 'ADL', 'CH', 'INF', 'HOTEL', 'ROOM',
            'PICK UP', 'ACT', 'SIZE', 'NAT',
            'GUIDE', 'Driver','TRANSFER', 'BOAT',
            'EGP', '$', '€', 'REMARKS'
        ]

        header_row = 3
        for col, header in enumerate(headers):
            sheet.write(header_row, col, header, header_format)
            sheet.set_column(col, col, 18)

        # ===== Data =====
        row = header_row + 1

        for reg in registrations:
            sheet.write(row, 0, reg.partner_id.name or '', cell_format)
            sheet.write(row, 1, reg.adult, cell_format)
            sheet.write(row, 2, reg.child, cell_format)
            sheet.write(row, 3, reg.infant, cell_format)
            sheet.write(row, 4, reg.hotel_id.name or '', cell_format)
            sheet.write(row, 5, reg.room_number or '', cell_format)
            sheet.write(row, 6, str(reg.pickup_time or ''), cell_format)
            sheet.write(row, 7, reg.event_ticket_id.name or '', cell_format)
            sheet.write(row, 8, reg.size or '', cell_format)
            sheet.write(row, 9, reg.nationality_id.name or '', cell_format)

            guides = ', '.join(reg.guide_ids.mapped('name'))
            sheet.write(row, 10, guides, cell_format)
            sheet.write(row, 11, reg.driver_id.name or '', cell_format)

            sheet.write(row, 12, reg.transfer or '', cell_format)
            sheet.write(row, 13, reg.vehicle_id.name or '', cell_format)

            sheet.write(row, 14, '', cell_format)
            sheet.write(row, 15, '', cell_format)
            sheet.write(row, 16, '', cell_format)
            sheet.write(row, 17, reg.remarks or '', cell_format)

            row += 1

