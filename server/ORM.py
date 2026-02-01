# Step 1-> add sql alchemy database url in the config.py file 
SQLALCHEMY_DATABASE_URI = "postgresql://postgres:password@localhost:5433/db_name"

# Step 2-> important imports
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, func, Text, ForeignKey, CheckConstraint, cast
from sqlalchemy.orm import relationship
# from sqlalchemy.sql import cast

# Step 3-> set up base class then set up database using sqlalchemy in the main.py and initialize it
class Base(DeclarativeBase):
    pass
db = SQLAlchemy(model_class=Base)
db.init_app(app)

# Step 4-> create a table as a class
class User(db.Model):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(100), nullable=False)

    posts: Mapped[list["BlogPost"]] = relationship("BlogPost", back_populates="post_author", lazy=True, cascade="all, delete-orphan")

class BlogPost(db.Model):
    __tablename__ = "blog_posts"
    # multi check constraints can be added together in the form of a tupple
    __table_args__ = (
        CheckConstraint("category IN ('tech','lifestyle','travel','education')", name="check_blog_category"),
        CheckConstraint("length(title) >= 5", name="check_title_length"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    author_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    subtitle: Mapped[str] = mapped_column(String(250), nullable=False)
    category: Mapped[str] = mapped_column(String(250), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    img_url: Mapped[str] = mapped_column(String(250), nullable=False)
    created_at: Mapped[str] = mapped_column(String(250), nullable=False, server_default=cast(func.current_date(), String))

    post_author: Mapped["User"] = relationship("User", back_populates="posts")

# Step 4-> create the tables
with app.app_context():
    db.create_all() 

# Step 5-> write sql queries using pythong commands using sqlalchemy
# For example->
@reviews_bp.route("/reviews/<int:event_id>", methods=["POST"])
@jwt_required()
def add_event_review(event_id):
    claims = get_jwt()
    user_id = claims["id"]

    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    rating = data.get("rating")
    comment = data.get("comment")

    if rating is None:
        return jsonify({"error": "Missing field: rating"}), 400

    if not (1 <= rating <= 5):
        return jsonify({"error": "rating must be between 1 and 5"}), 400

    try:
        # ✅ Check if user attended (paid order exists)
        attendance_stmt = (
            db.select(Order)
            # .join(OrderItem) -> we can write just this as well without explicitly writing the join condition inside the brakcets if proper foreign key rel has been defined between Order and OrderItem tables
            .join(OrderItem, OrderItem.order_id == Order.id)
            .join(TicketType, TicketType.id == OrderItem.ticket_type_id)
            .where(
                Order.user_id == user_id,
                Order.status == "paid",
                TicketType.event_id == event_id
            )
        )

        attended = db.session.execute(attendance_stmt).scalar()

        if not attended:
            return jsonify({
                "error": "You can only review events you have attended"
            }), 403

        # ✅ Insert review
        insert_stmt = db.insert(Review).values(
            user_id=user_id,
            event_id=event_id,
            rating=rating,
            comment=comment
        )

        db.session.execute(insert_stmt)
        db.session.commit()

        return jsonify({
            "code": 201,
            "status": "success",
            "message": "review added successfully"
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
    

# | Feature                 | Where used           |
# | ----------------------- | -------------------- |
# | `db.select()`           | Both routes          |
# | `db.insert()`           | POST route           |
# | `.where()`              | Filters              |
# | `.join()`               | Table joins          |
# | `.order_by()`           | GET reviews          |
# | `.limit()`              | Attendance check     |
# | `.scalar()`             | Attendance existence |
# | `.all()`                | Fetch multiple rows  |
# | `db.session.execute()`  | All queries          |
# | `db.session.commit()`   | Insert               |
# | `db.session.rollback()` | Error handling       |

