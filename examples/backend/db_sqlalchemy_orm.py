# Example 2: The same chat data through SQLAlchemy's ORM.
from sqlalchemy import ForeignKey, create_engine, func, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    # One user has many messages. This is not a column.
    messages: Mapped[list["Message"]] = relationship(
        back_populates="user"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    # The foreign key links each message to a row in users.
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    role: Mapped[str]
    content: Mapped[str]
    tokens: Mapped[int]
    user: Mapped["User"] = relationship(back_populates="messages")


# "sqlite://" is a database in memory. create_all makes the
# tables from the two classes above.
engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as session:
    ada = User(
        name="Ada",
        messages=[
            Message(
                role="user", content="What is an ORM?", tokens=4
            ),
            Message(
                role="assistant",
                content="A map from objects to tables.",
                tokens=7,
            ),
        ],
    )
    ben = User(
        name="Ben",
        messages=[
            Message(role="user", content="Why use one?", tokens=3),
        ],
    )
    # add_all marks the objects to save; commit writes the rows.
    session.add_all([ada, ben])
    session.commit()

    # SELECT with WHERE: only the user messages.
    stmt = select(Message.content).where(Message.role == "user")
    print("User messages:")
    for content in session.scalars(stmt):
        print(" ", content)

    # JOIN: each message knows its user through the relationship.
    print("\nAll messages with user names:")
    stmt = select(Message).order_by(Message.id)
    for msg in session.scalars(stmt):
        print(" ", msg.user.name, "|", msg.role, "|", msg.content)

    # GROUP BY: tokens per user name.
    print("\nTokens per user:")
    stmt = (
        select(User.name, func.sum(Message.tokens))
        .join(Message, Message.user_id == User.id)
        .group_by(User.name)
        .order_by(User.name)
    )
    for name, total in session.execute(stmt):
        print(" ", name, "used", total, "tokens")

    # UPDATE: change an object, then commit.
    msg = session.get(Message, 2)
    msg.content = "A map from Python objects to database tables."
    session.commit()

    # DELETE: remove an object, then commit.
    msg = session.get(Message, 3)
    session.delete(msg)
    session.commit()

    count = session.scalar(
        select(func.count()).select_from(Message)
    )
    print("\nMessages after delete:", count)
