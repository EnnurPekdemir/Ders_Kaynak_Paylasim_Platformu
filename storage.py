"""
Çift Modlu Dosya Depolama Katmanı (Yerel Disk + Supabase Storage)
Canlı ortamda SUPABASE_URL ve SUPABASE_SERVICE_KEY tanımlıysa dosyaları
kalıcı olarak Supabase Storage kovasında saklar; yerel geliştirmede uploads/ kullanır.
"""

import os
from urllib.parse import quote
import requests
from flask import Response, abort, send_from_directory


def is_cloud_enabled(app) -> bool:
    """Supabase Storage yapılandırmasının aktif olup olmadığını döndürür."""
    return bool(app.config.get('SUPABASE_URL') and app.config.get('SUPABASE_SERVICE_KEY'))


def _supabase_object_url(app, filename: str) -> str:
    base = app.config['SUPABASE_URL'].rstrip('/')
    bucket = quote(app.config.get('SUPABASE_BUCKET', 'notes'), safe='')
    safe_name = quote(filename.lstrip('/'), safe='/')
    return f"{base}/storage/v1/object/{bucket}/{safe_name}"


def _supabase_headers(app, content_type: str | None = None, upsert: bool = False) -> dict:
    key = app.config['SUPABASE_SERVICE_KEY']
    headers = {
        'apikey': key,
    }
    # Yeni Supabase sb_secret_ anahtarları JWT değildir; Bearer olarak gönderilmemelidir.
    if not key.startswith('sb_secret_'):
        headers['Authorization'] = f'Bearer {key}'
    if content_type:
        headers['Content-Type'] = content_type
    if upsert:
        headers['x-upsert'] = 'true'
    return headers


def _ensure_supabase_bucket(app) -> None:
    """Supabase Storage kovası mevcut değilse otomatik olarak private kova oluşturur."""
    base = app.config['SUPABASE_URL'].rstrip('/')
    bucket_raw = app.config.get('SUPABASE_BUCKET', 'notes').strip() or 'notes'
    resp = requests.post(
        f"{base}/storage/v1/bucket",
        headers=_supabase_headers(app, content_type='application/json'),
        json={'id': bucket_raw, 'name': bucket_raw, 'public': False},
        timeout=15,
    )
    if resp.status_code not in (200, 201, 409):
        app.logger.warning(f"Supabase bucket oluşturma yanıtı ({resp.status_code}): {resp.text[:200]}")


def save_file_bytes(app, filename: str, data: bytes, content_type: str = 'application/pdf') -> None:
    """Dosya baytlarını yerel diske veya Supabase Storage'a kaydeder."""
    if is_cloud_enabled(app):
        url = _supabase_object_url(app, filename)
        headers = _supabase_headers(app, content_type=content_type, upsert=True)
        resp = requests.post(url, headers=headers, data=data, timeout=30)
        if resp.status_code in (400, 404) and 'bucket' in resp.text.lower():
            _ensure_supabase_bucket(app)
            resp = requests.post(url, headers=headers, data=data, timeout=30)
        if resp.status_code not in (200, 201):
            raise RuntimeError(f"Supabase Storage yükleme hatası ({resp.status_code}): {resp.text[:300]}")
        return

    upload_dir = app.config['UPLOAD_FOLDER']
    os.makedirs(upload_dir, exist_ok=True)
    target_path = os.path.join(upload_dir, filename)
    with open(target_path, 'wb') as f:
        f.write(data)


def serve_stored_file(
    app,
    filename: str,
    as_attachment: bool = False,
    download_name: str | None = None,
    mimetype: str | None = None,
):
    """Kayıtlı dosyayı güvenli şekilde istemciye sunar."""
    if is_cloud_enabled(app):
        url = _supabase_object_url(app, filename)
        resp = requests.get(
            url,
            headers=_supabase_headers(app),
            timeout=30,
        )
        if resp.status_code == 404:
            abort(404, description="Dosya bulunamadı.")
        if resp.status_code != 200:
            app.logger.error(f"Supabase Storage okuma hatası ({resp.status_code}): {resp.text[:200]}")
            abort(502, description="Dosya depolama servisinden alınamadı.")

        resolved_type = mimetype or resp.headers.get('Content-Type') or 'application/octet-stream'
        disposition_type = 'attachment' if as_attachment else 'inline'
        safe_download = (download_name or os.path.basename(filename)).replace('"', '')
        ascii_fallback = safe_download.encode('ascii', 'ignore').decode('ascii').strip() or 'belge.pdf'
        utf8_encoded = quote(safe_download, safe='')
        headers = {
            'Content-Disposition': f'{disposition_type}; filename="{ascii_fallback}"; filename*=UTF-8\'\'{utf8_encoded}',
            'Cache-Control': 'private, max-age=3600',
            'X-Content-Type-Options': 'nosniff',
        }
        return Response(resp.content, status=200, mimetype=resolved_type, headers=headers)

    upload_dir = app.config['UPLOAD_FOLDER']
    full_path = os.path.join(upload_dir, filename)
    if not os.path.isfile(full_path):
        abort(404, description="Dosya bulunamadı.")

    kwargs = {'as_attachment': as_attachment}
    if download_name:
        kwargs['download_name'] = download_name
    if mimetype:
        kwargs['mimetype'] = mimetype
    return send_from_directory(upload_dir, filename, **kwargs)


def read_file_bytes(app, filename: str) -> bytes:
    """Kayıtlı dosyanın ham baytlarını yerel diskten veya Supabase Storage'dan okur."""
    if is_cloud_enabled(app):
        url = _supabase_object_url(app, filename)
        resp = requests.get(
            url,
            headers=_supabase_headers(app),
            timeout=30,
        )
        if resp.status_code == 404:
            raise FileNotFoundError(f"Dosya bulunamadı: {filename}")
        if resp.status_code != 200:
            raise RuntimeError(f"Supabase Storage okuma hatası ({resp.status_code}): {resp.text[:200]}")
        return resp.content

    full_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.isfile(full_path):
        raise FileNotFoundError(f"Dosya bulunamadı: {filename}")
    with open(full_path, 'rb') as f:
        return f.read()


def delete_stored_file(app, filename: str | None) -> None:
    """Kayıtlı dosyayı yerel diskten veya Supabase Storage'dan siler."""
    if not filename:
        return
    if is_cloud_enabled(app):
        try:
            url = _supabase_object_url(app, filename)
            requests.delete(url, headers=_supabase_headers(app), timeout=15)
        except Exception as exc:
            app.logger.warning(f"Supabase Storage silme hatası ({filename}): {exc}")
        return

    try:
        full_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.isfile(full_path):
            os.remove(full_path)
    except Exception as exc:
        app.logger.warning(f"Yerel dosya silinirken hata ({filename}): {exc}")
