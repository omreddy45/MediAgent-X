import os
import smtplib
from pathlib import Path
from email.message import EmailMessage
from dotenv import load_dotenv

# Import FastMCP to create the server
from mcp.server.fastmcp import FastMCP

load_dotenv()

# Create MCP server
mcp = FastMCP("MediAgent Email Server")

@mcp.tool()
def send_email_report(to_email: str, pdf_path: str, patient_name: str) -> str:
    """
    Sends the generated PDF medical report to the provided email address via SMTP.
    """
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    
    if not smtp_user or not smtp_pass:
        return f"[MOCK EMAIL] To: {to_email} | Attachment: {pdf_path}. Note: Set SMTP_USER and SMTP_PASS in .env to send real emails."
        
    if not os.path.exists(pdf_path):
        return f"Error: Cannot send email. Attachment not found at {pdf_path}"

    try:
        msg = EmailMessage()
        msg["Subject"] = f"MediAgent-X: Your Clinical Reasoning Report ({patient_name})"
        msg["From"] = f"MediAgent-X <{smtp_user}>"
        msg["To"] = to_email
        
        # Email Body
        msg.set_content(
            f"Hello {patient_name},\n\n"
            f"Attached is your AI-generated Clinical Reasoning Report from MediAgent-X.\n\n"
            f"⚠️ DISCLAIMER: This is NOT a medical diagnosis. Please consult a qualified healthcare professional before taking any action based on this report.\n\n"
            f"Stay healthy,\nMediAgent-X System"
        )
        
        # Attach PDF
        with open(pdf_path, 'rb') as f:
            pdf_data = f.read()
            pdf_name = Path(pdf_path).name
            
        msg.add_attachment(
            pdf_data, 
            maintype='application', 
            subtype='pdf', 
            filename=pdf_name
        )
        
        # Send Email
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
            
        return f"Successfully sent PDF report to {to_email}"
        
    except Exception as e:
        return f"Error sending email to {to_email}: {str(e)}"

if __name__ == "__main__":
    mcp.run()
