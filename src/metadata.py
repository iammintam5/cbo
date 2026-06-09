# Metadata của bài toán Social Media Distributed Query Optimization.
# Có thể chỉnh trực tiếp các thông số ở đây khi demo.

METADATA = {
    # Cardinality
    "users_card": 10_000,
    "posts_card": 1_000_000,

    # Record size
    "user_size": 100,      # bytes
    "post_size": 200,      # bytes, giả định bổ sung để mô phỏng
    "user_id_size": 8,     # bytes

    # Storage
    "page_size": 4096,     # bytes/page

    # Data location
    "users_site": "SiteA",
    "posts_site": "SiteB",

    # Social media assumption
    # Nếu SELECTIVITY = 0.10, filtered_users = 1,000.
    # Với 100 posts/user, matched_posts = 100,000.
    "avg_posts_per_selected_user": 100,
}

# Cost constants đúng theo đề bài.
COST = {
    "C_cpu": 0.001,
    "C_io": 0.01,
    "C_msg": 1,
    "C_tr": 0.0001,
}
