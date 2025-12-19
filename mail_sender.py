"""
Mail gönderme modülü
"""
import aiosmtplib
import subprocess
import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class MailSender:
    def __init__(self, smtp_host: str, smtp_port: int, smtp_user: str = "", 
                 smtp_password: str = "", use_tls: bool = False):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.use_tls = use_tls

    async def _send_via_sendmail(self, message: MIMEMultipart) -> bool:
        """sendmail/postfix kullanarak mail gönder"""
        try:
            # sendmail komutunu bul
            sendmail_path = None
            for path in ['/usr/sbin/sendmail', '/usr/bin/sendmail', 'sendmail']:
                result = subprocess.run(['which', path], capture_output=True, text=True)
                if result.returncode == 0:
                    sendmail_path = result.stdout.strip()
                    break
            
            if not sendmail_path:
                logger.error("sendmail komutu bulunamadı")
                return False
            
            # Mail mesajını string'e çevir
            msg_str = message.as_string()
            
            # sendmail ile gönder
            process = await asyncio.create_subprocess_exec(
                sendmail_path, '-t', '-i',
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate(input=msg_str.encode('utf-8'))
            
            if process.returncode == 0:
                logger.info("Mail sendmail ile başarıyla gönderildi")
                return True
            else:
                logger.error(f"sendmail hatası: {stderr.decode('utf-8')}")
                return False
                
        except Exception as e:
            logger.error(f"sendmail gönderme hatası: {e}")
            return False

    async def send_email(self, to_email: str, subject: str, html_content: str, 
                        from_email: Optional[str] = None) -> bool:
        """
        Mail gönder
        
        Args:
            to_email: Alıcı e-posta adresi
            subject: Mail konusu
            html_content: HTML içerik
            from_email: Gönderen e-posta (None ise smtp_user kullanılır)
        
        Returns:
            bool: Başarılı ise True
        """
        try:
            from_email = from_email or self.smtp_user or "noreply@bbdkguvenlik.com"
            
            # Mail mesajı oluştur
            message = MIMEMultipart('alternative')
            message['From'] = from_email
            message['To'] = to_email
            message['Subject'] = subject

            # HTML içeriği ekle
            html_part = MIMEText(html_content, 'html', 'utf-8')
            message.attach(html_part)

            # Önce SMTP ile dene
            try:
                smtp_kwargs = {
                    'hostname': self.smtp_host,
                    'port': self.smtp_port,
                    'use_tls': self.use_tls,
                }
                
                if self.smtp_user and self.smtp_password:
                    smtp_kwargs['username'] = self.smtp_user
                    smtp_kwargs['password'] = self.smtp_password

                await aiosmtplib.send(message, **smtp_kwargs)
                logger.info(f"Mail SMTP ile başarıyla gönderildi: {to_email} (From: {from_email})")
                return True
            except Exception as smtp_error:
                logger.warning(f"SMTP gönderme başarısız: {smtp_error}, sendmail deneniyor...")
                # SMTP başarısız olursa sendmail dene
                return await self._send_via_sendmail(message)
            
        except Exception as e:
            logger.error(f"Mail gönderme hatası: {e}")
            return False

    async def send_template_email(self, to_email: str, template_from: str, 
                                 subject: str, html_content: str) -> bool:
        """
        Şablon maili gönder
        From adresi şablondaki orijinal adres olarak kalır (değiştirilmez)
        Mail bbdkguvenlik.com sunucusu üzerinden gönderilir
        """
        try:
            # From adresini şablondaki orijinal adres olarak kullan (değiştirme)
            from_email = template_from if template_from else "noreply@bbdkguvenlik.com"
            
            # Mail mesajı oluştur
            message = MIMEMultipart('alternative')
            message['From'] = from_email
            message['To'] = to_email
            message['Subject'] = subject

            # HTML içeriği ekle
            html_part = MIMEText(html_content, 'html', 'utf-8')
            message.attach(html_part)

            # Önce SMTP ile dene
            try:
                smtp_kwargs = {
                    'hostname': self.smtp_host,
                    'port': self.smtp_port,
                    'use_tls': self.use_tls,
                }
                
                if self.smtp_user and self.smtp_password:
                    smtp_kwargs['username'] = self.smtp_user
                    smtp_kwargs['password'] = self.smtp_password

                await aiosmtplib.send(message, **smtp_kwargs)
                logger.info(f"Şablon maili SMTP ile başarıyla gönderildi: {to_email} (From: {from_email}, Via: bbdkguvenlik.com)")
                return True
            except Exception as smtp_error:
                logger.warning(f"SMTP gönderme başarısız: {smtp_error}, sendmail deneniyor...")
                # SMTP başarısız olursa sendmail dene
                success = await self._send_via_sendmail(message)
                if success:
                    logger.info(f"Şablon maili sendmail ile başarıyla gönderildi: {to_email} (From: {from_email}, Via: bbdkguvenlik.com)")
                return success
            
        except Exception as e:
            logger.error(f"Şablon maili gönderme hatası: {e}")
            return False
