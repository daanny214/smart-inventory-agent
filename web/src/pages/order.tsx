import { useParams } from "react-router";

import { OrderCard } from "../components/order-card";
import { Loaded, PageHead } from "../components/ui";
import { fmt } from "../lib/format";
import { useOrder } from "../lib/queries";

export const OrderPage = () => {
  const { number = "" } = useParams();
  const order = useOrder(number);
  return (
    <div className="page narrow">
      <PageHead back={{ to: "/orders", label: "Orders" }} title={number} lead={order.data && `Drafted ${fmt(order.data.day)} for ${order.data.supplier}`} />
      <Loaded query={order} what="the order">{(o) => <OrderCard order={o} />}</Loaded>
    </div>
  );
};
