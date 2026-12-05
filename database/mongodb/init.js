db = db.getSiblingDB('bookstore');
db.books.createIndex({title: 1}); db.books.createIndex({author: 1}); db.reviews.createIndex({book_id: 1});
