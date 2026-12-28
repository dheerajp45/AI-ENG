# Lesson: Python fundamentals, part 1 (the basics).
# Variables, types, f-strings, operators, if, loops.

# A variable is a name that points to a value.
# The = sign means "store this value under this name".
name = "Ada"
age = 36
height = 1.68
is_student = False

# type() tells you what kind of value you have.
print(type(name))
print(type(age))
print(type(height))
print(type(is_student))

# An f-string puts values inside text. Put f before the quote.
print(f"{name} is {age} years old.")

# Numbers work like a calculator.
print(7 + 3)      # addition
print(7 // 2)     # floor division: keeps only the whole part
print(7 / 2)      # normal division: gives 3.5

# Comparison operators give True or False.
print(age > 18)
print(age == 36)

# Logical operators combine True and False.
print(is_student and age > 18)
print(is_student or age > 18)
print(not is_student)

# if, elif and else choose one path.
score = 72
if score >= 90:
    grade = "A"
elif score >= 70:
    grade = "B"
else:
    grade = "C"
print(f"Score {score} gets grade {grade}")

# for loop: do something once for each number in range(3).
for number in range(3):
    print("loop number", number)

# while loop: repeat while the condition is still True.
countdown = 3
while countdown > 0:
    print("countdown", countdown)
    countdown = countdown - 1
print("liftoff")

# break stops a loop early. continue skips to the next turn.
for number in range(10):
    if number == 2:
        continue      # skip the number 2
    if number == 5:
        break         # stop the whole loop at 5
    print("seen", number)
