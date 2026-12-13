from app.models.responses import DataResponse, Health


def get_health() -> DataResponse[Health]:
    return DataResponse(data=Health())
