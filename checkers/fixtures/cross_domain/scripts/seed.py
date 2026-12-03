def cross_script():
    return "/* seed */ INSERT INTO accounting_entries SELECT * FROM payments"
