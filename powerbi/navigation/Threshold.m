let
    Rows = #table({"minimum"}, {{10},{20},{30},{50},{100},{200}}),
    Selected = Table.SelectColumns(Rows,{"minimum"}),
    Typed = Table.TransformColumnTypes(Selected,{{"minimum", Int64.Type}})
in
    Typed
