import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app


def send_booking_confirmation(to_email, client_name, service_name, booking_date, start_time):
    """
    Šalje email potvrdu klijentu nakon kreiranja rezervacije.
    Failures su logirane ali ne blokiraju booking flow.
    """
    cfg = current_app.config

    if not cfg.get('MAIL_USERNAME') or not cfg.get('MAIL_PASSWORD'):
        current_app.logger.info(
            f"[EMAIL] SMTP nije konfigurisan. Preskačem slanje na {to_email}"
        )
        return False

    subject = f"Barberly — Potvrda termina ({booking_date})"

    html_body = f"""
    <div style="font-family: -apple-system, sans-serif; max-width: 500px; margin: 0 auto;
                padding: 2rem; background: #f8f9fa; border-radius: 8px;">
        <h2 style="color: #1B2A4A; margin-bottom: 0.5rem;">Barberly</h2>
        <hr style="border: 1px solid #E2E8F0; margin: 1rem 0;">

        <p>Poštovani <strong>{client_name}</strong>,</p>

        <p>Vaš termin je uspješno kreiran i čeka odobrenje:</p>

        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 8px;
                    padding: 1rem; margin: 1rem 0;">
            <p style="margin: 0.3rem 0;"><strong>Usluga:</strong> {service_name}</p>
            <p style="margin: 0.3rem 0;"><strong>Datum:</strong> {booking_date}</p>
            <p style="margin: 0.3rem 0;"><strong>Vrijeme:</strong> {start_time}</p>
            <p style="margin: 0.3rem 0;"><strong>Status:</strong> Na čekanju</p>
        </div>

        <p style="color: #6B7B8D; font-size: 0.9rem;">
            Dobit ćete obavijest kada frizer odobri vaš termin.
        </p>

        <hr style="border: 1px solid #E2E8F0; margin: 1rem 0;">
        <p style="color: #94A3B8; font-size: 0.8rem; text-align: center;">
            Barberly — Vaš frizer na klik
        </p>
    </div>
    """

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = cfg['MAIL_SENDER']
    msg['To'] = to_email
    msg.attach(MIMEText(html_body, 'html'))

    try:
        with smtplib.SMTP(cfg['MAIL_SERVER'], cfg['MAIL_PORT']) as server:
            server.starttls()
            server.login(cfg['MAIL_USERNAME'], cfg['MAIL_PASSWORD'])
            server.sendmail(cfg['MAIL_SENDER'], to_email, msg.as_string())
        current_app.logger.info(f"[EMAIL] Potvrda poslana na {to_email}")
        return True
    except Exception as e:
        current_app.logger.error(f"[EMAIL] Greška pri slanju na {to_email}: {e}")
        return False
