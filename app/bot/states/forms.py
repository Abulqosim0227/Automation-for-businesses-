from aiogram.fsm.state import State, StatesGroup


class OnboardingStates(StatesGroup):
    waiting_language = State()
    waiting_business_name = State()
    waiting_business_type = State()


class AddProductStates(StatesGroup):
    waiting_name = State()
    waiting_price = State()
    waiting_currency = State()
    waiting_quantity = State()
    waiting_category = State()
    waiting_bonus = State()
    waiting_warehouse = State()


class RecordSaleStates(StatesGroup):
    selecting_products = State()
    entering_quantity = State()
    selecting_customer = State()
    selecting_contract = State()
    selecting_payment = State()
    confirming = State()


class AddCustomerStates(StatesGroup):
    waiting_name = State()
    waiting_phone = State()


class CreateInvoiceStates(StatesGroup):
    selecting_customer = State()
    adding_items = State()
    item_description = State()
    item_quantity = State()
    item_price = State()
    setting_due_date = State()
    confirming = State()


class EditProductStates(StatesGroup):
    waiting_field = State()
    waiting_value = State()


class AddContractStates(StatesGroup):
    selecting_customer = State()
    entering_number = State()
    entering_description = State()
    entering_responsible = State()
    entering_start_date = State()
    entering_end_date = State()
    confirming = State()


class LoyaltyStates(StatesGroup):
    waiting_points = State()


class AddWarehouseStates(StatesGroup):
    waiting_name = State()
    waiting_address = State()


class AddStaffStates(StatesGroup):
    waiting_telegram_id = State()
    waiting_name = State()
    waiting_role = State()
