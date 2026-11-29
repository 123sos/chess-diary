from pathlib import Path
import streamlit as st
import db

st.set_page_config(page_title="Шаховий щоденник і тактика", layout="wide")
db.init_db()

st.sidebar.title("Мій щоденник")
page = st.sidebar.radio(
    "Навігація",
    ["Каталог", "Керування списком", "Про автора"],
    label_visibility="collapsed",
)

if page == "Каталог":
    st.title("Шаховий щоденник і тактика")
    stats = db.get_stats()

    c1, c2, c3 = st.columns(3)
    c1.metric("У списку", stats["total"])
    c2.metric("Розібрано", stats["solved"])
    avg_text = f"{stats['avg_rating']} / 10" if stats["avg_rating"] is not None else "—"
    c3.metric("Середня оцінка", avg_text)

    query = st.text_input("Пошук за назвою", placeholder="Наприклад, Сицилійський захист")

    cats = ["Усі категорії"] + [r["name"] for r in db.get_categories()]
    statuses = ["Усі статуси"] + db.STATUSES

    f1, f2 = st.columns(2)
    sel_cat = f1.selectbox("Категорія", cats)
    sel_status = f2.selectbox("Статус", statuses)

    rows = db.get_entries(query=query, category=sel_cat, status=sel_status)
    st.subheader(f"Каталог · {len(rows)}")

    table_data = [
        {
            "Назва": r["title"],
            "Рік": r["year"],
            "Формат": r["format"],
            "Категорія": r["category"],
            "Статус": r["status"],
            "Оцінка": "—" if r["rating"] is None else r["rating"],
        }
        for r in rows
    ]
    st.dataframe(table_data, use_container_width=True, hide_index=True)

elif page == "Керування списком":
    st.title("Керування списком")
    categories = db.get_categories()
    cat_names = [c["name"] for c in categories]
    cat_id_by_name = {c["name"]: c["id"] for c in categories}

    st.subheader("Додати запис")
    with st.form("add_form", clear_on_submit=True):
        title = st.text_input("Назва", max_chars=120)
        col1, col2 = st.columns(2)
        year = col1.number_input("Рік", min_value=1500, max_value=2100, value=2026)
        fmt = col2.selectbox("Формат", db.FORMATS)
        cat_name = st.selectbox("Категорія", cat_names)
        col3, col4 = st.columns(2)
        status = col3.selectbox("Статус", db.STATUSES)
        rating_choice = col4.selectbox("Оцінка після розбору", ["Без оцінки"] + list(range(1, 11)))
        submitted = st.form_submit_button("Зберегти запис")

    if submitted:
        rating_val = None if rating_choice == "Без оцінки" else int(rating_choice)
        try:
            db.add_entry(title, int(year), fmt, cat_id_by_name[cat_name], status, rating_val)
            st.success(f"Збережено «{title.strip()}».")
            st.rerun()
        except ValueError as err:
            st.error(str(err))

    st.divider()
    st.subheader("Редагування та видалення")
    entries = db.get_entries()
    if entries:
        labels = {f"{e['id']}: {e['title']}": e for e in entries}
        selected_label = st.selectbox("Оберіть запис", list(labels.keys()))
        target = labels[selected_label]

        with st.form("edit_form"):
            e_title = st.text_input("Назва", value=target["title"], max_chars=120)
            c1, c2 = st.columns(2)
            e_year = c1.number_input("Рік", min_value=1500, max_value=2100, value=int(target["year"]))
            e_fmt = c2.selectbox("Формат", db.FORMATS, index=db.FORMATS.index(target["format"]))
            e_cat = st.selectbox("Категорія", cat_names, index=cat_names.index(target["category"]))
            c3, c4 = st.columns(2)
            e_status = c3.selectbox("Статус", db.STATUSES, index=db.STATUSES.index(target["status"]))
            rating_opts = ["Без оцінки"] + list(range(1, 11))
            def_rating_idx = 0 if target["rating"] is None else rating_opts.index(int(target["rating"]))
            e_rating_choice = c4.selectbox("Оцінка після розбору", rating_opts, index=def_rating_idx)

            b1, b2 = st.columns(2)
            save_btn = b1.form_submit_button("Зберегти зміни")
            del_btn = b2.form_submit_button("Видалити запис")

        if save_btn:
            r_val = None if e_rating_choice == "Без оцінки" else int(e_rating_choice)
            try:
                db.update_entry(target["id"], e_title, int(e_year), e_fmt, cat_id_by_name[e_cat], e_status, r_val)
                st.success(f"Збережено «{e_title.strip()}».")
                st.rerun()
            except ValueError as err:
                st.error(str(err))

        if del_btn:
            db.delete_entry(target["id"])
            st.success(f"Видалено «{target['title']}».")
            st.rerun()

elif page == "Про автора":
    st.title("Про автора")
    st.subheader("Демків Микола")
    st.write("Група П-31")

    img_path = Path(__file__).with_name("author.jpg")
    if img_path.exists():
        st.image(str(img_path), width=280)
    else:
        st.info("Додайте фото у файл assets/author.jpg")    

    st.divider()
    st.subheader("Підбір позиції для розбору")
    cat_names = [c["name"] for c in db.get_categories()]
    pick_cat = st.selectbox("Оберіть категорію", cat_names)
    suggestion = db.pick_unsolved_by_category(pick_cat)
    if suggestion:
        st.write(
            f"Рекомендовано: **{suggestion['title']}** ({suggestion['year']}, "
            f"{suggestion['format']}, статус: *{suggestion['status']}*)"
        )
    else:
        st.write("У цій категорії вже немає нерозібраних записів.")