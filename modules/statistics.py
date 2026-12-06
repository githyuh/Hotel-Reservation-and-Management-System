from datetime import timedelta
class Statistics:
    def __init__(self,hotel):
        self.hotel=hotel
    def _check(self,start,end):
        if end<start:
            raise ValueError("end date cannot be before the start date")
    def reservations(self,start,end):
        self._check(start,end)
        count=0
        for res in self.hotel.reservations:
            if start <= res.arrival  <= end:
                count+=1
        return count
    def occupancy(self,start,end):
        self._check(start,end)
        total_rooms=len(self.hotel.rooms)
        if total_rooms==0:
            return 0
        occupied_nights=0
        for res in self.hotel.reservations:
            if res.status!="cancelled" :
                first=max(res.arrival,start)
                last=min(res.departure,end+timedelta(days=1))
                nights_inside=(last-first).days
                if nights_inside>0:
                    occupied_nights+=nights_inside*len(res.stays)
        days=(end-start).days+1
        return occupied_nights/(total_rooms*days)*100
    def revenue(self,start,end):
        self._check(start,end)
        total_price=0
        service_total=0
        for res in self.hotel.reservations:
            if start <= res.arrival <= end and res.status!="cancelled":
                total_price+=res.total_price()
                service_total+=res.service_total()
        return total_price, service_total
    def cancellations(self,start,end):
        self._check(start,end)
        count=0
        fee=0
        for res in self.hotel.reservations:
            if start <= res.arrival<= end and res.status=="cancelled":
                count+=1
                fee+=res.cancellation_fee
        return count, fee
    def by_category(self,start,end):
        self._check(start,end)
        result={"standard":0,"deluxe":0,"suite":0}
        for res in self.hotel.reservations:
            if start <= res.arrival <= end and res.status!="cancelled":
                for stay in res.stays:
                    room=self.hotel.get_room(stay.room.number)
                    result[room.category]+=1
        return result
    def unpaid_guests(self):
        result=[]
        for i in range(len(self.hotel.reservations)):
            res=self.hotel.reservations[i]
            if res.status=="checked_out" or res.status=="cancelled":
               if res.balance()>0:
                   result.append((self.hotel.guests[res.guest_id].name,i+1,res.balance()))
        return result
