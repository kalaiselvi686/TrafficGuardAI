"""Idempotent management command to seed realistic sample data for TrafficGuard AI.

All seeded records are clearly flagged as sample/simulated data so users never
mistake them for live city sensor feeds.
"""
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from dashboard.models import AccidentHotspot
from emergency.models import Hospital
from parking.models import ParkingLot, ParkingSlot
from services.models import ServiceLocation
from traffic.models import TrafficRecord

User = get_user_model()


class Command(BaseCommand):
    help = "Seed sample traffic records, accident hotspots, parking lots, hospitals, and fallback POIs."

    def handle(self, *args, **options):
        # 1. Demo admin/operator user (only if not already present)
        if not User.objects.filter(username="admin").exists():
            admin_user = User.objects.create_superuser("admin", "admin@trafficguard.local", "Admin@12345")
            admin_user.first_name = "Control"
            admin_user.last_name = "Admin"
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Created demo superuser: admin / Admin@12345"))

        if not User.objects.filter(username="demo").exists():
            demo_user = User.objects.create_user("demo", "demo@trafficguard.local", "Demo@12345")
            demo_user.first_name = "Demo"
            demo_user.last_name = "Commuter"
            demo_user.save()
            self.stdout.write(self.style.SUCCESS("Created demo user: demo / Demo@12345"))

        # 2. Accident Hotspots
        hotspots = [
            ("Silk Board Junction", "High merge conflict between ORR and Hosur Road flyover.", 12.9177, 77.6238, "Critical", 24),
            ("Hebbal Flyover Merge", "Sudden lane narrowing from airport corridor.", 13.0358, 77.5970, "High", 18),
            ("KR Puram Hanging Bridge", "Heavy bus & freight weaving zone during peak hours.", 13.0012, 77.6745, "High", 16),
            ("Majestic Central Circle", "Dense pedestrian and bus terminal crossings.", 12.9767, 77.5713, "Medium", 11),
            ("Tin Factory Junction", "Metro bottleneck with frequent rear-end minor collisions.", 12.9968, 77.6683, "High", 14),
            ("Dairy Circle Signal", "Busy ambulance corridor intersection.", 12.9388, 77.6004, "Medium", 9),
        ]
        for name, desc, lat, lon, risk, incidents in hotspots:
            AccidentHotspot.objects.get_or_create(
                name=name,
                defaults={
                    "description": desc,
                    "latitude": lat,
                    "longitude": lon,
                    "risk_level": risk,
                    "reported_incidents": incidents,
                    "is_sample_data": True,
                },
            )

        # 3. Sample Traffic Records (only insert if table is empty)
        if not TrafficRecord.objects.exists():
            sample_records = [
                ("MG Road Metro Junction", "Downtown", 12.9756, 77.6066, 86, 22.5, "High", "Clear"),
                ("Silk Board Junction", "Highway", 12.9177, 77.6238, 134, 14.2, "High", "Rain"),
                ("Indiranagar 100ft Rd", "Arterial", 12.9719, 77.6412, 58, 34.0, "Medium", "Clear"),
                ("Koramangala Sony World", "Downtown", 12.9352, 77.6245, 74, 26.8, "Medium", "Clear"),
                ("Hebbal Flyover", "Highway", 13.0358, 77.5970, 112, 19.5, "High", "Fog"),
                ("Jayanagar 4th Block", "Residential", 12.9250, 77.5938, 29, 41.2, "Low", "Clear"),
                ("Whitefield ITPL Main", "Arterial", 12.9850, 77.7366, 67, 29.4, "Medium", "Clear"),
                ("Sadashivanagar Park Rd", "Residential", 13.0068, 77.5813, 21, 46.5, "Low", "Clear"),
            ]
            for loc, jtype, lat, lon, cnt, spd, cong, wth in sample_records:
                TrafficRecord.objects.create(
                    location_name=loc,
                    junction_type=jtype,
                    latitude=lat,
                    longitude=lon,
                    vehicle_count=cnt,
                    avg_speed_kmh=spd,
                    congestion_level=cong,
                    weather=wth,
                    notes="Sample seeded record for dashboard demonstration.",
                    is_simulated_seed=True,
                )

        # 4. Smart Parking Lots & Slots
        lots_spec = [
            ("MG Road Smart Plaza", "MG Road, Near Metro Station", 12.9752, 77.6050, Decimal("50.00"), True, 12),
            ("Koramangala Nexus Hub", "80 Feet Road, Koramangala", 12.9345, 77.6114, Decimal("40.00"), True, 10),
            ("Majestic Transit Park", "Kempegowda Bus Station Rd", 12.9774, 77.5720, Decimal("30.00"), False, 10),
        ]
        for lot_name, addr, lat, lon, rate, has_ev, num_slots in lots_spec:
            lot, _ = ParkingLot.objects.get_or_create(
                name=lot_name,
                defaults={
                    "address": addr,
                    "latitude": lat,
                    "longitude": lon,
                    "hourly_rate": rate,
                    "has_ev_charging": has_ev,
                },
            )
            prefix = lot_name.split()[0][:2].upper()
            for idx in range(1, num_slots + 1):
                floor = "B1" if idx <= num_slots // 2 else "G"
                if has_ev and idx in (1, 2):
                    stype = "ev"
                elif idx == 3:
                    stype = "accessible"
                elif idx >= num_slots - 1:
                    stype = "bike"
                else:
                    stype = "standard"
                status = "maintenance" if idx == num_slots else "available"
                ParkingSlot.objects.get_or_create(
                    lot=lot,
                    slot_code=f"{prefix}-{idx:02d}",
                    defaults={"floor": floor, "slot_type": stype, "status": status},
                )

        # 5. Hospitals
        hospitals = [
            ("Victoria Government Hospital", "Fort Road, K.R. Market", 12.9634, 77.5738, "080-26701150", "Available"),
            ("Manipal Hospital Old Airport Rd", "HAL Old Airport Road", 12.9592, 77.6480, "080-25024444", "Available"),
            ("St. John's Medical College Hospital", "Sarjapur Road, Koramangala", 12.9298, 77.6203, "080-22065000", "Limited"),
            ("NIMHANS Emergency Center", "Hosur Road, Lakkasandra", 12.9432, 77.5968, "080-26995000", "Available"),
            ("Aster CMI Hospital", "Hebbal, Bellary Road", 13.0545, 77.5917, "080-43420100", "Available"),
        ]
        for name, addr, lat, lon, phone, cap in hospitals:
            Hospital.objects.get_or_create(
                name=name,
                defaults={
                    "address": addr,
                    "latitude": lat,
                    "longitude": lon,
                    "emergency_phone": phone,
                    "capacity_status": cap,
                },
            )

        # 6. Fallback Nearby Service Locations (clearly flagged as sample data)
        pois = [
            ("St. Martha's Hospital", "hospital", "Nrupathunga Road", "080-22275081", 12.9710, 77.5867),
            ("Apollo Specialty Hospital", "hospital", "Jayanagar 3rd Block", "080-26304050", 12.9310, 77.5839),
            ("IndianOil City Fuel Hub", "fuel", "Residency Road", "1800-2333-555", 12.9719, 77.6012),
            ("HP AutoCare Fuel Station", "fuel", "Indiranagar 100ft Rd", "080-25251234", 12.9742, 77.6409),
            ("BESCOM Fast EV Hub", "ev_charging", "MG Road Metro Plaza", "1912", 12.9756, 77.6061),
            ("Tata Power EV Charger", "ev_charging", "Koramangala 4th Block", "1800-209-5161", 12.9364, 77.6261),
            ("Central Smart Parking Bay", "parking", "Cubbon Park Gate 2", "080-22864114", 12.9763, 77.5929),
            ("Brigade Multi-Level Parking", "parking", "Brigade Road", "080-41129900", 12.9711, 77.6075),
            ("QuickTow 24x7 Roadside Aid", "roadside", "Outer Ring Road", "1033", 12.9502, 77.6422),
            ("City Highway Breakdown Assist", "roadside", "Hebbal Flyover Service Rd", "1033", 13.0332, 77.5951),
        ]
        for name, cat, addr, phone, lat, lon in pois:
            ServiceLocation.objects.get_or_create(
                name=name,
                category=cat,
                defaults={
                    "address": addr,
                    "phone": phone,
                    "latitude": lat,
                    "longitude": lon,
                    "open_24_7": True,
                    "is_sample_data": True,
                },
            )

        self.stdout.write(self.style.SUCCESS("Seeded sample data successfully!"))
