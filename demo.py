from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Operator, Source, SourceOperatorWeight, Lead, Contact
from app.services import DistributionService

DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

Base.metadata.create_all(bind=engine)

db = SessionLocal()

print("=" * 80)
print("MINI-CRM LEAD DISTRIBUTION DEMO")
print("=" * 80)

# 1. Create operators
print("\n1. Creating operators...")
op1 = Operator(name="Иван", is_active=True, max_active_contacts=10)
op2 = Operator(name="Мария", is_active=True, max_active_contacts=10)
op3 = Operator(name="Сергей", is_active=True, max_active_contacts=10)

db.add_all([op1, op2, op3])
db.commit()

print(f"   ✓ Created: {op1.name}, {op2.name}, {op3.name}")

# 2. Create sources
print("\n2. Creating sources...")
source1 = Source(name="Telegram Bot", description="Main telegram bot")
source2 = Source(name="WhatsApp Bot", description="WhatsApp integration")

db.add_all([source1, source2])
db.commit()

print(f"   ✓ Created: {source1.name}, {source2.name}")

print("\n3. Setting operator weights for Telegram (proportions: 30%, 50%, 20%)...")
w1 = SourceOperatorWeight(source_id=source1.id, operator_id=op1.id, weight=30)
w2 = SourceOperatorWeight(source_id=source1.id, operator_id=op2.id, weight=50)
w3 = SourceOperatorWeight(source_id=source1.id, operator_id=op3.id, weight=20)

db.add_all([w1, w2, w3])
db.commit()

print(f"   ✓ {op1.name}: weight=30 (30%)")
print(f"   ✓ {op2.name}: weight=50 (50%)")
print(f"   ✓ {op3.name}: weight=20 (20%)")


print("\n4. Setting operator weights for WhatsApp (proportions: 25%, 25%, 50%)...")
w4 = SourceOperatorWeight(source_id=source2.id, operator_id=op1.id, weight=25)
w5 = SourceOperatorWeight(source_id=source2.id, operator_id=op2.id, weight=25)
w6 = SourceOperatorWeight(source_id=source2.id, operator_id=op3.id, weight=50)

db.add_all([w4, w5, w6])
db.commit()

print(f"   ✓ {op1.name}: weight=25 (25%)")
print(f"   ✓ {op2.name}: weight=25 (25%)")
print(f"   ✓ {op3.name}: weight=50 (50%)")

print("\n5. Simulating lead distribution (100 contacts to Telegram)...")
distribution = {op1.name: 0, op2.name: 0, op3.name: 0}

for i in range(100):
    lead = DistributionService.get_or_create_lead(
        db, f"lead_{i}@example.com", f"Lead {i}"
    )
    DistributionService.distribute_contact(
        db, lead.id, source1.id, f"Message from lead {i}"
    )

for op_id, op in [(op1.id, op1), (op2.id, op2), (op3.id, op3)]:
    count = db.query(Contact).filter(
        (Contact.operator_id == op_id) & (Contact.source_id == source1.id)
    ).count()
    distribution[op.name] = count

print("   Distribution results (should be close to 30%, 50%, 20%):")
for name, count in distribution.items():
    percentage = (count / 100) * 100
    print(f"   ✓ {name}: {count} contacts ({percentage:.1f}%)")

print("\n6. Testing same lead from multiple sources...")
lead = DistributionService.get_or_create_lead(
    db, "+79991234567", "John Doe"
)

contact1 = DistributionService.distribute_contact(
    db, lead.id, source1.id, "Hi from Telegram"
)
contact2 = DistributionService.distribute_contact(
    db, lead.id, source2.id, "Hi from WhatsApp"
)

contacts = db.query(Contact).filter(Contact.lead_id == lead.id).all()
print(f"   ✓ Lead {lead.external_id} has {len(contacts)} contacts from {len(set(c.source_id for c in contacts))} sources")

# 7. Test operator capacity limit
print("\n7. Testing operator capacity limit (max 10 active)...")
op_test = Operator(name="TestOp", is_active=True, max_active_contacts=3)
src_test = Source(name="TestBot", is_active=True)
db.add_all([op_test, src_test])
db.commit()

# Assign weight
w_test = SourceOperatorWeight(
    source_id=src_test.id, operator_id=op_test.id, weight=100
)
db.add(w_test)
db.commit()

# Try to create more than capacity allows
assigned_count = 0
for i in range(10):
    lead = DistributionService.get_or_create_lead(
        db, f"capacity_test_{i}@example.com", f"Capacity Lead {i}"
    )
    DistributionService.distribute_contact(db, lead.id, src_test.id)

# Count actual assignments
actual_assigned = db.query(Contact).filter(
    (Contact.source_id == src_test.id) & (Contact.operator_id == op_test.id)
).count()

print(f"   ✓ Created 10 contacts, but only {actual_assigned} were assigned (limit=3)")
print(f"   ✓ {10 - actual_assigned} contacts have no operator (operator_id=NULL)")

# 8. Statistics
print("\n8. Final statistics:")
print(f"   ✓ Total operators: {db.query(Operator).count()}")
print(f"   ✓ Total sources: {db.query(Source).count()}")
print(f"   ✓ Total leads: {db.query(Lead).count()}")
print(f"   ✓ Total contacts: {db.query(Contact).count()}")
print(f"   ✓ Avg contacts per operator: {db.query(Contact).count() / db.query(Operator).count():.1f}")

print("\n" + "=" * 80)
print("✓ Demo completed successfully!")
print("=" * 80)

db.close()
