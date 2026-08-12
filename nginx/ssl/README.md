# SSL Certificates for Production

This directory should contain SSL certificates for production HTTPS.

## For Development/Testing

Generate self-signed certificates:

```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout key.pem -out cert.pem -subj "/C=US/ST=Test/L=Test/O=Test/CN=localhost"
```

## For Production

Use Let's Encrypt or your organization's certificate authority:

```bash
certbot certonly --webroot -w /var/www/html -d hr.aegislens.example.com -d candidates.aegislens.example.com
```

## Security Notes

- Never commit real private keys to version control
- Use strong encryption (RSA 2048+ or ECDSA)
- Set appropriate file permissions (600 for keys, 644 for certificates)
- Enable HTTP to HTTPS redirect in nginx.conf
