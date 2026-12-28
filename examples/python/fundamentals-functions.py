# Lesson: Python fundamentals, part 3 (functions and errors).

# A function is a named block of code you can reuse.
# def starts it. return sends a result back to the caller.
def double(number):
    return number * 2

print("double of 4 is", double(4))

# A default value is used when the caller leaves it out.
def greet(name, greeting="Hello"):
    return f"{greeting}, {name}!"

print(greet("Sam"))
print(greet("Sam", greeting="Good morning"))

# Keyword arguments: name the value you pass in.
def total_price(price, tax_rate=0.1, tip=0):
    return price + price * tax_rate + tip

print("total:", total_price(10))
print("total:", total_price(10, tip=2))
print("total:", total_price(price=20, tax_rate=0.5))

# A returned value can be stored and used later.
def make_label(item, count):
    return f"{count} x {item}"

label = make_label("eggs", 12)
print(label)

# try and except: handle a bad value without crashing.
def safe_number(text):
    try:
        return int(text)
    except ValueError:
        print("not a number:", text)
        return 0

print(safe_number("42"))
print(safe_number("forty"))

# raise: make your own error when the input is wrong.
def check_age(age):
    if age < 0:
        raise ValueError("age cannot be negative")
    return age

try:
    check_age(-5)
except ValueError as error:
    print("caught:", error)
finally:
    print("check done")
