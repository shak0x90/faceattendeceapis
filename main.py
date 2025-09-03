from fastapi import FastAPI
from database import Base, engine
import models
from routes import auth_routes,faces_routes,sync_routes,attendance_routes,assignment_routes  # and others later

# create tables on startup (dev)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Face Attendance SaaS")
app.include_router(auth_routes.router)
app.include_router(faces_routes.router)
app.include_router(sync_routes.router)
app.include_router(attendance_routes.router)
app.include_router(assignment_routes.router)


@app.get("/")
def root():
    return {"message": "Face Attendance SaaS API running 🚀"}

