"""Presupuesto explícito de minutos desde fin reservado hasta ceremonia."""

ROAD={'rafel':0,'antoni':20,'putxet':20,'josep':25,'canto':20,'kiko':25}

def timing(ceremony,site,setup_minutes=120):
    same=site=='rafel'
    readiness=15+25
    to_site=5 if same else 10+ROAD[site]+10+5
    checkin=15
    setup=ceremony-setup_minutes if same else None
    latest=ceremony-readiness-to_site-checkin
    if setup is not None:
        latest=min(latest,setup-15)
    return {'latest_end':latest,'to_site':to_site,'readiness':readiness,
            'checkin':checkin,'setup':setup,'road':ROAD[site]}
