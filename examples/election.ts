type Node = {
  name: string;
  description?: string;
  supertags: [{
    /* Election */
    id: '_g_RBmNtz4ML'
  }];
  children: [
    {
      /* Municipality */
      type: 'field';
      attributeId: 'WJBwGjH7RYUr';
      children: [{
        dataType: 'reference';
        id:
        | 'fP_f_e4UItoW' /* Brookline */
        | 'H_nbJzBrEIOI' /* Norfolk County */
        | 'JWfxWv8S_-NI' /* Massachusetts */
        | 'g4K0FxUE1kx1' /* US */;
      }];
    },
    {
      /* Position */
      type: 'field';
      attributeId: 'GMHA_WJbdW67';
      children: [{
        dataType: 'reference';
        id: string;
      }];
    },
    {
      /* Max Votes */
      type: 'field';
      attributeId: '1gWvIn2IS75M';
      children: Node[];
    },
    {
      /* Voted For */
      type: 'field';
      attributeId: 'sBdkud6hU3J5';
      children: Node[];
    },
    {
      /* Other Candidates */
      type: 'field';
      attributeId: 'Ilfzy8KuHX1_';
      children: Node[];
    },
    {
      /* Year */
      type: 'field';
      attributeId: 'bZ7xK1PE4lkb';
      children: Node[];
    },
    {
      /* Term (yrs) */
      type: 'field';
      attributeId: 'rCvdrO7wXyRR';
      children: Node[];
    },
    {
      /* Winner */
      type: 'field';
      attributeId: 'kowontFr9g9N';
      children: Node[];
    },
  ];
};
