import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import config
from datetime import datetime


class EmailClient:
    def __init__(self):
        email_config = config["email"]
        self.smtp_host = email_config["smtp_host"]
        self.smtp_port = email_config["smtp_port"]
        self.smtp_user = email_config["smtp_user"]
        self.smtp_password = email_config["smtp_password"]
        self.to_email = email_config["to_email"]

    def _format_date(self, date_str):
        try:
            date_obj = datetime.fromisoformat(date_str).date()
            return date_obj.strftime("%b %d, %Y")
        except:
            return date_str

    def _get_bro_greeting(self):
        greetings = [
            "What's up, bro?",
            "Hey legend,",
            "Alright my guy,",
            "Yo, Trip Daddy here,",
            "What's good, chief?",
            "Listen up, you absolute unit,",
            "Who's your trip daddy? That's right, it's me.",
            "What's good, big dawg?"
        ]
        import random
        return random.choice(greetings)

    def _get_bro_closing(self, deals_count):
        closings = [
            f"Time to lock in one of these {deals_count} deals before they're gone, bro.",
            f"Don't sleep on these {deals_count} flights - at least one is calling your name.",
            f"Stop being cheap and actually send it. Book one of these {deals_count} flights, you legend.",
            f"These {deals_count} deals won't last forever. Time to pull the trigger and book something.",
            f"Your wallet might be crying, but future you will thank you. Book one of these {deals_count} flights, bro.",
            f"Remember, money comes and goes, but the memories last forever. Book one of these {deals_count} deals."
        ]
        import random
        return random.choice(closings)

    def send_deals_email(self, deals, rate_limiter_stats=None, scan_stats=None, no_deals_message=None):
        if not self.smtp_user or not self.smtp_password or not self.to_email:
            print("Email not configured - missing credentials")
            return False

        if not deals and not no_deals_message:
            return False

        greeting = self._get_bro_greeting()
        
        if not deals:
            closing = "Keep checking back - deals pop up all the time, bro."
            html_parts = [f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <h2 style="color: #666;">📭 TripDaddy Scan Complete - No Deals Found</h2>
            <p><strong>{greeting}</strong></p>
            <p>{no_deals_message or "I scanned the flights but didn't find any deals matching your criteria this time."}</p>
            """]
        else:
            closing = self._get_bro_closing(len(deals))
            html_parts = [f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <h2 style="color: #d32f2f;">🔥 TripDaddy Flight Deals - Who's Your Trip Daddy?</h2>
        <p><strong>{greeting}</strong></p>
        """]

        if rate_limiter_stats or scan_stats:
            monthly_remaining = rate_limiter_stats.get("monthly_remaining", 0) if rate_limiter_stats else 0
            
            scan_percentage = ""
            if scan_stats:
                requests_made = scan_stats.get("requests_made", 0)
                total_combinations = scan_stats.get("total_combinations", 0)
                if total_combinations > 0:
                    percentage = (requests_made / total_combinations) * 100
                    scan_percentage = f"""
                <p style="margin: 5px 0;">This scan: <strong>{requests_made}/{total_combinations}</strong> combinations scanned (<strong>{percentage:.1f}%</strong>)</p>
                """
            
            html_parts.append(f"""
            <div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin: 15px 0;">
                <p style="margin: 5px 0;"><strong>📊 Scan Status:</strong></p>
                {scan_percentage}
                <p style="margin: 5px 0;">Monthly API quota remaining: <strong>{monthly_remaining}</strong></p>
            </div>
            """)

        if deals:
            html_parts.append("<h3>Here are the deals that made me say 'bro, that's insane':</h3>")
            html_parts.append("<ul style='list-style: none; padding: 0;'>")

            for deal in deals:
                origin = deal['origin_iata']
                dest = deal['dest_iata']
                country = deal.get('dest_country', '')
                dep_date = self._format_date(deal['dep_date'])
                ret_date = self._format_date(deal['ret_date'])
                price = deal['price_usd']
                stops = deal.get('stops', 0)
                stops_text = "Direct flight" if stops == 0 else f"{stops} stop{'s' if stops > 1 else ''}"
                date_range = deal.get('date_range_name', '')
                booking_link = deal.get('booking_link', '')

                country_text = f" ({country})" if country else ""
                date_range_text = f" <em style='color: #666;'>[{date_range}]</em>" if date_range else ""

                deal_html = f"""
                <li style="margin-bottom: 20px; padding: 15px; background-color: #fafafa; border-left: 4px solid #d32f2f; border-radius: 3px;">
                    <div style="font-size: 18px; font-weight: bold; margin-bottom: 8px;">
                        {origin} → {dest}{country_text} — <span style="color: #d32f2f;">${price:.2f}</span>
                    </div>
                    <div style="margin: 5px 0; color: #555;">
                        <strong>Depart:</strong> {dep_date} → <strong>Return:</strong> {ret_date}{date_range_text}
                    </div>
                    <div style="margin: 5px 0; color: #666;">
                        {stops_text}
                    </div>
                """
                
                if booking_link:
                    deal_html += f"""
                    <div style="margin-top: 10px;">
                        <a href="{booking_link}" style="background-color: #d32f2f; color: white; padding: 8px 15px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">Book This Deal →</a>
                    </div>
                    """
                
                deal_html += "</li>"
                html_parts.append(deal_html)

            html_parts.append("</ul>")
        
        html_parts.append(f"<p><strong>{closing}</strong></p>")
        if deals:
            html_parts.append(f"<p style='color: #666; font-size: 12px;'>Showing top {len(deals)} deals from {datetime.now().strftime('%B %d, %Y')}</p>")
        html_parts.append("</body></html>")

        html_body = "".join(html_parts)

        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = self.to_email
            if deals:
                msg['Subject'] = f"🔥 {len(deals)} Cheap Flight Deals - Don't Miss Out!"
            else:
                msg['Subject'] = f"📭 TripDaddy Scan Complete - No Deals Found"
            msg.attach(MIMEText(html_body, 'html'))

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

            print(f"Email sent successfully to {self.to_email}")
            return True
        except Exception as e:
            print(f"Email error: {e}")
            return False
