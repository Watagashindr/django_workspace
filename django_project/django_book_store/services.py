from django.db.models import Count, Sum
from .models import Order, OrderDetails

def update_order_summary(order_num):

    order = Order.objects.get(Order_num=order_num)

    summary = OrderDetails.objects.filter(
        OrderDetails_num=order
    ).aggregate(
        detail_count=Count('id'),
        total_amount=Sum('OrderDetails_Amount')
    )

    order.Order_detail = summary['detail_count']
    order.Order_amount = summary['total_amount'] or 0

    order.save(update_fields=['Order_detail', 'Order_amount'])